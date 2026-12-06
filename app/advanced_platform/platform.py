"""Composed runtime: multi-server connections, policy, budget, audit, lifecycle.

This is the small orchestration layer the individual modules are missing.
It keeps the registry's rules authoritative (namespacing, per-server locks,
one-retry policy, typed errors) and adds only:

* a bridge that routes each ``server`` name to its own stdio/HTTP session,
* eager/lazy startup and atomic reload through :class:`ToolLifecycle`,
* a redacted JSONL audit trail with no argument payloads,
* a ``call()`` entry point that records start/finish/error events.

``PlatformRuntime`` is the object to hand to a planner/executor.  It is safe
to call concurrently; locks are per server, so different servers can run in
parallel while one server keeps its own session serial.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Mapping

from .errors import ToolError
from .lifecycle import ToolLifecycle, normalize_connections
from .observability import Tracer
from .policy import ApprovalManager, AuditLog, BudgetGovernor, ToolPolicy
from .registry import MCPServerConfig, ToolBridge, ToolRegistry
from .stdio_bridge import build_bridge


class MultiBridge(ToolBridge):
    """A bridge fan-out that owns one child session per server.

    The registry is deliberately server-agnostic; it calls ``bridge`` with the
    server name.  Without this adapter a single stdio bridge cannot represent
    several MCP servers, which is the whole point of a multi-server platform.
    """

    def __init__(self, connections: Mapping[str, MCPServerConfig]) -> None:
        self._connections = {str(name): config for name, config in connections.items()}
        self._bridges: dict[str, ToolBridge] = {}

    def _bridge(self, server: str) -> ToolBridge:
        try:
            return self._bridges[server]
        except KeyError:
            config = self._connections.get(server)
            if config is None:
                raise ToolError(
                    "registry", server, "discovery", f"unknown server {server!r}", retryable=False
                )
            if not config.enabled:
                raise ToolError(
                    "registry",
                    server,
                    "discovery",
                    f"server {server!r} is disabled",
                    retryable=False,
                )
            bridge = build_bridge(config)
            self._bridges[server] = bridge
            return bridge

    async def list_tools(self, server: str) -> list[dict[str, Any]]:
        return await self._bridge(server).list_tools(server)

    async def call_tool(
        self, server: str, tool: str, arguments: dict[str, Any], *, timeout_s: float
    ) -> Any:
        return await self._bridge(server).call_tool(server, tool, arguments, timeout_s=timeout_s)

    async def reset(self, server: str) -> None:
        await self._bridge(server).reset(server)

    async def close(self, server: str | None = None) -> None:
        names = [server] if server else list(self._bridges)
        for name in names:
            bridge = self._bridges.pop(name, None)
            if bridge is not None:
                try:
                    await bridge.close()
                except Exception:  # noqa: BLE001 - shutdown stays best-effort
                    pass


class PlatformRuntime:
    """Ready-to-use tool platform with policy, budget, approvals and audit."""

    def __init__(
        self,
        connections: Mapping[str, MCPServerConfig] | list[MCPServerConfig] | str | Path,
        *,
        policy: ToolPolicy | None = None,
        budget: BudgetGovernor | None = None,
        approvals: ApprovalManager | None = None,
        tracer: Tracer | None = None,
        audit: AuditLog | None = None,
        max_retries: int = 1,
        eager: bool = True,
    ) -> None:
        if isinstance(connections, (str, Path)):
            from .lifecycle import load_connections

            connections = load_connections(connections)
        self.configs = normalize_connections(connections)
        self.policy = policy or ToolPolicy()
        self.budget = budget or BudgetGovernor()
        self.approvals = approvals or ApprovalManager(mode="manual")
        self.tracer = tracer or Tracer()
        self.audit = audit or AuditLog()
        self.max_retries = max(0, max_retries)
        self.default_eager = eager
        if policy is None:
            # A default policy must follow the platform's eager flag: reload
            # forwards policy.eager, so a lazy platform must stay lazy.
            self.policy.eager = self.default_eager

        self.bridge = MultiBridge(self.configs)
        self.registry = ToolRegistry(
            self.bridge,
            policy=self.policy,
            budget=self.budget,
            approvals=self.approvals,
            tracer=self.tracer,
            max_retries=self.max_retries,
        )
        self.lifecycle = ToolLifecycle(
            registry=self.registry,
            policy=self.policy,
            budget=self.budget,
            approvals=self.approvals,
            tracer=self.tracer,
            max_retries=self.max_retries,
        )
        self._started = False

    async def start(self) -> dict[str, Any]:
        """Start eager servers; optional servers stay lazy unless eager=True."""
        result = await self.lifecycle.start(self.configs, eager=self.default_eager)
        self._started = True
        self._audit(
            "lifecycle.start",
            swapped=bool(result.get("swapped", True)),
            tools=len(result.get("tools") or []),
        )
        return result

    async def call(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        *,
        timeout_s: float | None = None,
        approval_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Any:
        started = time.perf_counter()
        self._audit("tool.call", tool=name, phase="start")
        try:
            result = await self.registry.call(
                name,
                arguments,
                timeout_s=timeout_s,
                approval_id=approval_id,
                metadata=metadata,
            )
            self._audit(
                "tool.call",
                tool=name,
                phase="finish",
                ms=round((time.perf_counter() - started) * 1000, 3),
            )
            return result
        except ToolError as exc:
            self._audit(
                "tool.error",
                tool=name,
                server=exc.server,
                phase=exc.phase.value,
                message=exc.safe_message(),
                retryable=exc.retryable,
                attempts=exc.metadata.get("attempts"),
                ms=round((time.perf_counter() - started) * 1000, 3),
            )
            raise

    def spec(self, name: str) -> Any:
        return self.registry[name]

    def tool_names(self) -> list[str]:
        return self.registry.tool_names

    async def reload(
        self,
        connections: Mapping[str, MCPServerConfig] | list[MCPServerConfig] | str | Path,
        *,
        eager: bool | None = None,
    ) -> dict[str, Any]:
        """Discover new servers and swap only when eager discovery is clean.

        The old bridge and registry stay live if discovery fails, so a bad
        config cannot take down a running platform.
        """
        if isinstance(connections, (str, Path)):
            from .lifecycle import load_connections

            connections = load_connections(connections)
        new_configs = normalize_connections(connections)
        old_bridge = self.bridge
        # Discover through a temporary bridge first: a failed reload must not
        # close healthy sessions or leave the registry pointed at a dead one.
        probe = MultiBridge(new_configs)
        self.registry.bridge = probe
        try:
            result = await self.lifecycle.reload(
                new_configs, eager=self.policy.eager if eager is None else eager
            )
        except Exception:
            self.registry.bridge = old_bridge
            raise
        if result.get("swapped"):
            self.bridge = probe
            self._audit("lifecycle.reload", swapped=True, tools=len(self.tool_names()))
            return result
        self.registry.bridge = old_bridge
        self._audit("lifecycle.reload", swapped=False, errors=result.get("errors"))
        return result

    async def shutdown(self) -> None:
        if self._started:
            try:
                await self.lifecycle.shutdown()
            finally:
                self._started = False
                self._audit("lifecycle.shutdown")
        else:
            await self.bridge.close()

    def health(self) -> dict[str, Any]:
        tools = set(self.tool_names())
        return {
            "started": self._started,
            "servers": {
                name: {
                    "enabled": config.enabled,
                    "eager": config.eager,
                    "tools": sorted(t for t in tools if t.startswith(f"{name}__")),
                }
                for name, config in self.configs.items()
            },
        }

    def _audit(self, event: str, **fields: Any) -> None:
        try:
            self.audit.append(event, actor="platform", **fields)
        except Exception:  # noqa: BLE001 - audit must never break a tool call
            pass


__all__ = ["MultiBridge", "PlatformRuntime"]
