"""Multi-server tool registry with namespacing, sessions, retry policy, and tracing.

Namespacing
-----------
Remote tools are exposed as ``server__tool``.  A collision is a hard error by
default: the runtime never silently lets one server's ``get_user`` shadow
another's.  ``replace=True`` is only accepted when the same server/tool is
being re-registered (for example after a schema refresh).

Sessions and retries
-------------------
Every server has one lock and one session.  A call that fails with an explicit
transient error is followed by one ``reset_server`` + retry.  Auth, schema,
permission, not-found, budget, and policy failures are non-retryable and fail
fast.  The bridge is responsible for raising ``ToolError(retryable=True)`` for
timeouts/transport failures; ``ToolRuntime`` also recognises common transport
exceptions as a fallback.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Protocol

from .errors import ErrorPhase, ToolConflictError, ToolError
from .observability import Span, Tracer
from .policy import ApprovalManager, BudgetGovernor, PolicyEngine, RateLimiter, ToolPolicy
from .redaction import redact_text
from .schemas import SchemaValidationError, validate_tool_arguments, validate_tool_output


def namespaced(server: str, tool: str) -> str:
    return f"{server}__{tool}"


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


@dataclass(frozen=True)
class ToolSpec:
    server: str
    tool: str
    name: str
    description: str = ""
    input_schema: dict[str, Any] = field(
        default_factory=lambda: {"type": "object", "properties": {}}
    )
    output_schema: dict[str, Any] | None = None
    dangerous: bool = False
    read_only: bool = True
    cost_usd: float = 0.0
    timeout_s: float = 30.0
    rate_per_second: float | None = None
    source: str = "mcp"

    @property
    def qualified_name(self) -> str:
        return self.name

    @classmethod
    def from_remote(
        cls,
        server: str,
        remote_tool: str,
        remote_schema: dict[str, Any],
        *,
        description: str | None = None,
        dangerous: bool = False,
        read_only: bool = True,
        cost_usd: float = 0.0,
        timeout_s: float = 30.0,
        rate_per_second: float | None = None,
        output_schema: dict[str, Any] | None = None,
    ) -> "ToolSpec":
        schema = remote_schema or {}
        annotations = schema.get("annotations") or schema.get("annotations_") or {}
        if isinstance(annotations, dict):
            dangerous = _as_bool(annotations.get("destructive"), dangerous)
            read_only = _as_bool(
                annotations.get("readOnly", annotations.get("read_only")), read_only
            )
        if output_schema is None:
            output_schema = schema.get("outputSchema") or schema.get("output_schema")
        output_schema = output_schema if isinstance(output_schema, dict) else None
        return cls(
            server=server,
            tool=remote_tool,
            name=namespaced(server, remote_tool),
            description=description
            or str(schema.get("description") or f"Run {server}/{remote_tool}"),
            input_schema=schema
            if schema.get("type") == "object"
            else {"type": "object", "properties": {}},
            output_schema=output_schema,
            dangerous=dangerous,
            read_only=read_only,
            cost_usd=cost_usd,
            timeout_s=timeout_s,
            rate_per_second=rate_per_second,
            source="mcp",
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "server": self.server,
            "tool": self.tool,
            "description": self.description,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "dangerous": self.dangerous,
            "read_only": self.read_only,
            "cost_usd": self.cost_usd,
            "timeout_s": self.timeout_s,
            "rate_per_second": self.rate_per_second,
            "source": self.source,
        }


@dataclass(frozen=True)
class MCPServerConfig:
    name: str
    enabled: bool = True
    eager: bool = True
    transport: str = "stdio"
    command: str | None = None
    args: tuple[str, ...] = ()
    env: dict[str, str] = field(default_factory=dict)
    url: str | None = None
    timeout_s: float = 30.0
    rate_per_second: float | None = None
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "enabled": self.enabled,
            "eager": self.eager,
            "transport": self.transport,
            "command": self.command,
            "args": list(self.args),
            "env": dict(self.env),
            "url": self.url,
            "timeout_s": self.timeout_s,
            "rate_per_second": self.rate_per_second,
            "description": self.description,
        }


class ToolBridge(Protocol):
    async def list_tools(self, server: str) -> list[dict[str, Any]]: ...

    async def call_tool(
        self, server: str, tool: str, arguments: dict[str, Any], *, timeout_s: float
    ) -> Any: ...

    async def reset(self, server: str) -> None: ...

    async def close(self, server: str | None = None) -> None: ...


class MockBridge:
    """In-memory bridge for tests and offline demos.

    ``tools`` maps ``(server, tool)`` to either a value, an async callable, or a
    sync callable.  ``discovery`` maps server -> tool schemas.  Errors can be
    injected with ``fail`` to exercise retry/lock behavior.
    """

    def __init__(
        self,
        *,
        tools: dict[tuple[str, str], Any] | None = None,
        discovery: dict[str, list[dict[str, Any]]] | None = None,
        fail: dict[tuple[str, str], int | str] | None = None,
    ) -> None:
        self.tools = dict(tools or {})
        self.discovery = {server: list(entries) for server, entries in (discovery or {}).items()}
        self.fail = dict(fail or {})
        self.calls: list[dict[str, Any]] = []
        self.resets: list[str] = []
        self._locks: dict[str, asyncio.Lock] = {}
        self._sessions: dict[str, int] = {}

    def _lock(self, server: str) -> asyncio.Lock:
        if server not in self._locks:
            self._locks[server] = asyncio.Lock()
        return self._locks[server]

    async def list_tools(self, server: str) -> list[dict[str, Any]]:
        async with self._lock(server):
            self._sessions[server] = self._sessions.get(server, 0) + 1
            if (server, "__list__") in self.fail:
                value = self.fail[(server, "__list__")]
                if isinstance(value, int) and value > 0:
                    self.fail[(server, "__list__")] = value - 1
                    raise ToolError(
                        server,
                        "tools/list",
                        ErrorPhase.DISCOVERY,
                        "discovery unavailable",
                        retryable=True,
                    )
                if isinstance(value, str):
                    raise ToolError(server, "tools/list", ErrorPhase.DISCOVERY, value)
            return list(self.discovery.get(server, []))

    async def call_tool(
        self, server: str, tool: str, arguments: dict[str, Any], *, timeout_s: float
    ) -> Any:
        async with self._lock(server):
            self.calls.append({"server": server, "tool": tool, "arguments": dict(arguments)})
            if (server, tool) in self.fail:
                value = self.fail[(server, tool)]
                if isinstance(value, int) and value > 0:
                    self.fail[(server, tool)] = value - 1
                    raise ToolError(
                        server, tool, ErrorPhase.CALL, "transient transport failure", retryable=True
                    )
                if isinstance(value, str):
                    raise ToolError(server, tool, ErrorPhase.CALL, value, retryable=False)
            handler = self.tools.get((server, tool))
            if handler is None:
                if (server, tool) in self.fail:
                    # Failure injection without a handler still completes
                    # successfully once the transient errors run out.

                    def handler(args: dict[str, Any]) -> dict[str, Any]:
                        return {"echo": args}
                else:
                    raise ToolError(
                        server, tool, ErrorPhase.CALL, f"unknown tool {tool!r}", retryable=False
                    )
            if inspect.iscoroutinefunction(handler):
                result = await handler(arguments)
            else:
                result = handler(arguments)
            if inspect.isawaitable(result):
                result = await result
            return result

    async def reset(self, server: str) -> None:
        self.resets.append(server)
        self._sessions[server] = self._sessions.get(server, 0) + 1

    async def close(self, server: str | None = None) -> None:
        return None


class ToolRegistry:
    """Registry and executor for namespaced tools."""

    def __init__(
        self,
        bridge: ToolBridge | None = None,
        *,
        policy: ToolPolicy | None = None,
        budget: BudgetGovernor | None = None,
        approvals: ApprovalManager | None = None,
        tracer: Tracer | None = None,
        max_retries: int = 1,
        on_span: Callable[[Span], None] | None = None,
        input_price_per_million: float = 0.0,
        output_price_per_million: float = 0.0,
    ) -> None:
        if bridge is None:
            raise ValueError("bridge is required")
        self.bridge = bridge
        self.policy_engine = PolicyEngine(policy or ToolPolicy())
        self.budget = budget or BudgetGovernor()
        self.approvals = approvals or ApprovalManager(mode="auto")
        self.tracer = tracer or Tracer(
            input_price_per_million=input_price_per_million,
            output_price_per_million=output_price_per_million,
        )
        self.max_retries = max(0, int(max_retries))
        self.on_span = on_span
        self._specs: dict[str, ToolSpec] = {}
        self._lazy: dict[str, ToolSpec] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._limits: dict[str, RateLimiter] = {}
        self._trace_id = uuid.uuid4().hex[:16]
        self._trace_spans: list[Span] = []
        self._trace_observer = on_span

    # -- discovery ---------------------------------------------------------

    async def collect(
        self,
        connections: Mapping[str, MCPServerConfig] | Iterable[MCPServerConfig],
        *,
        eager: bool = True,
    ) -> tuple[list[ToolSpec], dict[str, str]]:
        if isinstance(connections, Mapping):
            configs = {str(name): config for name, config in connections.items()}
        else:
            configs = {str(server.name): server for server in connections}
        specs: list[ToolSpec] = []
        errors: dict[str, str] = {}
        for name, config in configs.items():
            if not config.enabled:
                continue
            remote_tools: list[dict[str, Any]] | None = None
            attempt = 0
            while True:
                try:
                    async with self._lock_for(name):
                        remote_tools = await self.bridge.list_tools(name)
                    if not isinstance(remote_tools, list):
                        raise ToolError(
                            name,
                            "tools/list",
                            ErrorPhase.DISCOVERY,
                            "bridge returned non-list",
                            retryable=False,
                        )
                    break
                except ToolError as exc:
                    if exc.retryable and attempt < self.max_retries:
                        attempt += 1
                        continue
                    errors[name] = exc.safe_message()
                    break
                except Exception as exc:  # noqa: BLE001 - discovery must not take down runtime
                    errors[name] = redact_text(f"{type(exc).__name__}: {exc}")
                    break
            if remote_tools is None:
                continue
            for remote in remote_tools:
                if not isinstance(remote, dict):
                    continue
                remote_name = str(remote.get("name") or remote.get("tool") or "")
                if not remote_name:
                    continue
                annotations = remote.get("annotations")
                if not isinstance(annotations, dict):
                    annotations = {}
                remote_read_only = remote.get("readOnly", remote.get("read_only"))
                if remote_read_only is None:
                    remote_read_only = annotations.get("readOnly", annotations.get("read_only"))
                if remote_read_only is not None:
                    read_only = _as_bool(remote_read_only, False)
                else:
                    read_only = True
                spec = ToolSpec.from_remote(
                    name,
                    remote_name,
                    remote.get("inputSchema") or remote.get("input_schema") or {},
                    description=remote.get("description"),
                    dangerous=_as_bool(
                        remote.get("dangerous")
                        or annotations.get("dangerous")
                        or annotations.get("destructive"),
                        False,
                    ),
                    read_only=read_only,
                    cost_usd=float(remote.get("cost_usd") or 0.0),
                    timeout_s=float(remote.get("timeout_s") or config.timeout_s),
                    rate_per_second=remote.get("rate_per_second", config.rate_per_second),
                    output_schema=remote.get("outputSchema") or remote.get("output_schema"),
                )
                specs.append(spec)
        return specs, errors

    async def discover(
        self,
        connections: Mapping[str, MCPServerConfig] | Iterable[MCPServerConfig],
        *,
        eager: bool | Mapping[str, bool] = True,
        refresh: bool = False,
    ) -> dict[str, Any]:
        specs, errors = await self.collect(connections)
        registered = 0
        lazy = 0
        if isinstance(eager, Mapping):
            eager_map = {name: bool(value) for name, value in eager.items()}
        elif eager is None:
            configs = (
                connections
                if isinstance(connections, Mapping)
                else {c.name: c for c in connections}
            )
            eager_map = {name: bool(cfg.eager) for name, cfg in configs.items()}
        else:
            eager_map = {}
        for spec in specs:
            use_eager = bool(eager_map.get(spec.server, True)) if eager_map else True
            if use_eager:
                try:
                    self.register(spec, replace=False)
                    registered += 1
                except ToolConflictError:
                    raise
            else:
                self._lazy[spec.name] = spec
                lazy += 1
        return {
            "registered": registered,
            "lazy": lazy,
            "errors": errors,
            "tools": [spec.to_dict() for spec in specs],
        }

    async def discover_tools(
        self,
        connections: Mapping[str, MCPServerConfig] | Iterable[MCPServerConfig],
        *,
        eager: bool = True,
    ) -> dict[str, Any]:
        return await self.discover(connections, eager=eager)

    async def reload(
        self,
        connections: Mapping[str, MCPServerConfig] | Iterable[MCPServerConfig],
        *,
        eager: bool = True,
    ) -> dict[str, Any]:
        """Atomically swap in a discovered tool set.

        Discovery and validation complete first.  If any server fails the old
        registry stays intact; on success the new set replaces the old one and
        servers that disappeared are closed.
        """
        if isinstance(connections, Mapping):
            configs = {str(name): config for name, config in connections.items()}
        else:
            configs = {str(server.name): server for server in connections}
        new_specs, errors = await self.collect(configs, eager=eager)
        if errors:
            raise ToolError(
                "config",
                "*",
                ErrorPhase.DISCOVERY,
                "reload failed: "
                + "; ".join(f"{name}: {message}" for name, message in sorted(errors.items())),
                retryable=False,
            )
        old_specs = self.list_tools()
        old_servers = {spec.server for spec in old_specs}
        if eager:
            self.replace_all(new_specs, lazy=False)
        else:
            self.replace_all(new_specs, lazy=True)
        new_servers = {str(config.name) for config in configs.values()}
        if old_servers - new_servers:
            for server in sorted(old_servers - new_servers):
                try:
                    await self.bridge.close(server)
                except Exception:  # noqa: BLE001 - cleanup must not fail a successful reload
                    pass
        return {
            "registered": len(new_specs),
            "lazy": 0 if eager else len(new_specs),
            "errors": {},
            "tools": [spec.to_dict() for spec in new_specs],
        }

    # -- registration ------------------------------------------------------

    def register(self, spec: ToolSpec, *, replace: bool = False) -> ToolSpec:
        existing = self._specs.get(spec.name)
        if existing is not None:
            same_tool = existing.server == spec.server and existing.tool == spec.tool
            if same_tool and replace:
                self._specs[spec.name] = spec
                return spec
            if same_tool and not replace:
                return existing
            raise ToolConflictError(
                spec.name,
                sorted(self._specs.keys()),
            )
        self._specs[spec.name] = spec
        if spec.name in self._lazy:
            self._lazy.pop(spec.name, None)
        return spec

    def register_many(self, specs: Iterable[ToolSpec], *, replace: bool = False) -> list[ToolSpec]:
        out: list[ToolSpec] = []
        for spec in specs:
            out.append(self.register(spec, replace=replace))
        return out

    def unregister(self, name: str) -> bool:
        return self._specs.pop(name, None) is not None

    def replace_all(self, specs: Iterable[ToolSpec], *, lazy: bool = False) -> list[ToolSpec]:
        """Atomically replace the executable set.

        The new set is fully validated before ``self._specs`` changes, so a
        conflict or duplicate never leaves a partially updated registry.
        """
        items = list(specs)
        new_specs = {spec.name: spec for spec in items}
        if len(new_specs) != len(items):
            raise ToolConflictError("duplicate tool names", sorted(new_specs))
        self._specs = new_specs
        self._lazy = {spec.name: spec for spec in items} if lazy else {}
        return sorted(new_specs.values(), key=lambda spec: spec.name)

    def get(self, name: str) -> ToolSpec | None:
        if name in self._specs:
            return self._specs[name]
        return self._lazy.get(name)

    def list_tools(self) -> list[ToolSpec]:
        merged = dict(self._lazy)
        merged.update(self._specs)
        return sorted(merged.values(), key=lambda spec: spec.name)

    @property
    def tool_names(self) -> list[str]:
        merged = dict(self._lazy)
        merged.update(self._specs)
        return sorted(merged)

    def __contains__(self, name: str) -> bool:
        return name in self._specs or name in self._lazy

    def __getitem__(self, name: str) -> ToolSpec:
        try:
            return self._specs[name]
        except KeyError as exc:
            raise ToolError(
                "registry",
                name,
                ErrorPhase.DISCOVERY,
                "unknown tool",
                retryable=False,
            ) from exc

    # -- execution ----------------------------------------------------------

    def _lock_for(self, server: str) -> asyncio.Lock:
        if server not in self._locks:
            self._locks[server] = asyncio.Lock()
        return self._locks[server]

    def _limiter_for(self, server: str, rate: float | None) -> RateLimiter:
        key = server if rate is None else f"{server}@{rate}"
        if key not in self._limits:
            self._limits[key] = RateLimiter(rate)
        return self._limits[key]

    def _resolve(self, name: str) -> ToolSpec:
        spec = self._specs.get(name)
        if spec is not None:
            return spec
        if name in self._lazy:
            return self._lazy[name]
        raise ToolError("registry", name, ErrorPhase.DISCOVERY, "unknown tool", retryable=False)

    async def call(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        *,
        approval_id: str | None = None,
        timeout_s: float | None = None,
        metadata: dict[str, Any] | None = None,
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        spec = self._resolve(name)
        async with self._lock_for(spec.server):
            return await self._call_locked(
                name,
                arguments,
                approval_id=approval_id,
                timeout_s=timeout_s,
                metadata=metadata,
                kwargs=kwargs,
            )

    async def _call_locked(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        *,
        approval_id: str | None = None,
        timeout_s: float | None = None,
        metadata: dict[str, Any] | None = None,
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        arguments = dict(arguments or {})
        if kwargs:
            arguments.update(kwargs)
        spec = self._resolve(name)
        policy = self.policy_engine.check(
            spec.name,
            dangerous=spec.dangerous,
            estimated_tokens=estimate_tokens(arguments),
            estimated_cost=spec.cost_usd,
        )
        if not policy.allowed:
            raise ToolError(
                "policy",
                spec.name,
                ErrorPhase.POLICY,
                "tool is denied by policy",
                retryable=False,
                metadata={"reasons": policy.reasons},
            )
        if policy.requires_approval:
            await self.approvals.ensure(
                spec.name,
                arguments,
                "policy requires explicit approval",
                risk="high" if spec.dangerous else "medium",
                approval_id=approval_id,
            )

        budget_decision = self.budget.assess(
            estimated_tokens=estimate_tokens(arguments),
            estimated_cost=spec.cost_usd,
        )
        if not budget_decision.allowed:
            raise ToolError(
                "budget",
                spec.name,
                ErrorPhase.BUDGET,
                budget_decision.reason,
                retryable=False,
                metadata=budget_decision.remaining,
            )
        if budget_decision.requires_approval:
            await self.approvals.ensure(
                spec.name,
                arguments,
                "soft budget threshold reached",
                risk="medium",
                approval_id=approval_id,
            )
            budget_decision = self.budget.assess(
                estimated_tokens=estimate_tokens(arguments),
                estimated_cost=spec.cost_usd,
                override=True,
            )
            if not budget_decision.allowed:
                raise ToolError(
                    "budget",
                    spec.name,
                    ErrorPhase.BUDGET,
                    budget_decision.reason,
                    retryable=False,
                )

        limiter = self._limiter_for(spec.server, spec.rate_per_second)
        try:
            if spec.input_schema:
                try:
                    validate_tool_arguments(arguments, spec.input_schema)
                except SchemaValidationError as exc:
                    raise ToolError(
                        spec.server,
                        spec.tool,
                        ErrorPhase.VALIDATE_INPUT,
                        "invalid arguments: " + "; ".join(exc.errors[:3]),
                        retryable=False,
                    ) from exc
        except ToolError as exc:
            raise ToolError(
                spec.server,
                spec.tool,
                ErrorPhase.VALIDATE_INPUT,
                exc.safe_message(),
                retryable=False,
                metadata={"reasons": exc.metadata.get("reasons", [])},
            ) from exc
        span = Span(
            trace_id=self._trace_id,
            span_id=uuid.uuid4().hex[:12],
            server=spec.server,
            tool=spec.tool,
            metadata={
                "input_tokens": estimate_tokens(arguments),
                "budget_remaining": budget_decision.remaining,
                **(metadata or {}),
            },
        )
        self._trace_spans.append(span)
        attempts = 0
        try:
            await limiter.acquire()
            result = await self._call_with_retry(
                spec,
                arguments,
                timeout_s or spec.timeout_s,
                span,
            )
            input_tokens = estimate_tokens(arguments)
            output_text = (
                json.dumps(result, ensure_ascii=False, default=str)
                if not isinstance(result, str)
                else result
            )
            output_tokens = estimate_tokens(output_text)
            if spec.output_schema:
                try:
                    validate_tool_output(result, spec.output_schema)
                except Exception as exc:  # noqa: BLE001 - convert to a stable typed error
                    raise ToolError(
                        spec.server,
                        spec.tool,
                        ErrorPhase.VALIDATE_OUTPUT,
                        "tool output failed schema validation",
                        retryable=False,
                        metadata={"validation_error": str(exc)[:500]},
                    ) from exc
            cost = estimate_cost(input_tokens, output_tokens)
            span.finish(
                status="ok",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost_usd=cost,
            )
            self.budget.record(tokens=input_tokens + output_tokens, cost_usd=cost)
            self._emit(span)
            return result
        except ToolError as exc:
            span.finish(status="error", error=exc.safe_message())
            self._emit(span)
            raise
        except Exception as exc:  # noqa: BLE001 - last-resort typed boundary
            tool_error = _classify_exception(spec, exc, attempts)
            span.finish(status="error", error=tool_error.safe_message())
            self._emit(span)
            raise tool_error from exc

    async def _call_with_retry(
        self,
        spec: ToolSpec,
        arguments: dict[str, Any],
        timeout_s: float,
        span: Span,
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        attempts = 0
        while True:
            try:
                return await asyncio.wait_for(
                    self.bridge.call_tool(spec.server, spec.tool, arguments, timeout_s=timeout_s),
                    timeout=timeout_s,
                )
            except ToolError as exc:
                if self._should_retry(exc, attempts):
                    attempts += 1
                    span.retries = attempts
                    await self._rebuild(spec.server)
                    continue
                raise ToolError(
                    exc.server or spec.server,
                    exc.tool or spec.tool,
                    exc.phase,
                    exc.safe_message(),
                    retryable=exc.retryable,
                    status_code=exc.status_code,
                    metadata={**exc.metadata, "attempts": attempts},
                ) from exc
            except (asyncio.TimeoutError, TimeoutError, ConnectionError, OSError, EOFError) as exc:
                if self._should_retry(
                    ToolError(
                        spec.server, spec.tool, ErrorPhase.CALL, "transport failure", retryable=True
                    ),
                    attempts,
                ):
                    attempts += 1
                    span.retries = attempts
                    await self._rebuild(spec.server)
                    continue
                raise ToolError(
                    spec.server,
                    spec.tool,
                    ErrorPhase.CALL,
                    "transport failure",
                    retryable=True,
                    cause=exc,
                ) from exc
            except Exception as exc:  # noqa: BLE001 - preserve typed non-retryable errors
                tool_error = _classify_exception(spec, exc, attempts)
                if self._should_retry(tool_error, attempts):
                    attempts += 1
                    span.retries = attempts
                    await self._rebuild(spec.server)
                    continue
                raise tool_error from exc

    def _should_retry(self, error: ToolError, attempts: int) -> bool:
        return (
            attempts < self.max_retries
            and error.retryable
            and error.phase
            in {
                ErrorPhase.CONNECT,
                ErrorPhase.CALL,
            }
        )

    async def _rebuild(self, server: str) -> None:
        try:
            await self.bridge.reset(server)
        except Exception:  # noqa: BLE001 - rebuild is best-effort; original error wins
            pass

    def _emit(self, span: Span) -> None:
        span.duration_ms = round((time.perf_counter() - span.started_at) * 1000, 3)
        self.tracer.record_span(
            span, input_tokens=span.input_tokens, output_tokens=span.output_tokens
        )
        if self._trace_observer is not None:
            self._trace_observer(span)

    async def close(self) -> None:
        try:
            await self.bridge.close()
        finally:
            self._specs.clear()
            self._lazy.clear()
            self._locks.clear()

    def trace_summary(self) -> dict[str, Any]:
        from .observability import summary_from_spans

        return summary_from_spans(self._trace_spans)


# Convenience alias used by callers that think of the executor as a runtime.
ToolRuntime = ToolRegistry


def estimate_tokens(value: Any) -> int:
    from .observability import estimate_tokens as _estimate

    return _estimate(value)


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    from .observability import estimate_cost_usd

    return estimate_cost_usd(input_tokens, output_tokens)


def _classify_exception(spec: ToolSpec, exc: BaseException, attempts: int) -> ToolError:
    text = str(exc)
    lowered = text.lower()
    if any(
        marker in lowered
        for marker in ("401", "403", "unauthorized", "forbidden", "permission denied")
    ):
        return ToolError(
            spec.server,
            spec.tool,
            ErrorPhase.CALL,
            "authorization or permission denied",
            retryable=False,
            cause=exc,
        )
    if any(marker in lowered for marker in ("not found", "no such tool", "unknown tool", "404")):
        return ToolError(
            spec.server,
            spec.tool,
            ErrorPhase.CALL,
            "tool or resource not found",
            retryable=False,
            cause=exc,
        )
    if any(marker in lowered for marker in ("schema", "invalid argument", "validation")):
        return ToolError(
            spec.server,
            spec.tool,
            ErrorPhase.VALIDATE_INPUT,
            "tool input/schema validation failed",
            retryable=False,
            cause=exc,
        )
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
        return ToolError(
            spec.server, spec.tool, ErrorPhase.CALL, "tool timed out", retryable=True, cause=exc
        )
    if isinstance(exc, (ConnectionError, OSError, EOFError)):
        return ToolError(
            spec.server, spec.tool, ErrorPhase.CALL, "transport failure", retryable=True, cause=exc
        )
    return ToolError(
        spec.server, spec.tool, ErrorPhase.CALL, "tool execution failed", retryable=False, cause=exc
    )
