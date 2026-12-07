"""Policy, budget, rate limiting, approval, and audit primitives."""

from __future__ import annotations

import asyncio
import fnmatch
import json
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

from .errors import ApprovalRequired, BudgetExceeded
from .observability import estimate_input_tokens


@dataclass
class PolicyDecision:
    allowed: bool
    requires_approval: bool = False
    reasons: list[str] = field(default_factory=list)
    policy_id: str = ""

    def __bool__(self) -> bool:
        return self.allowed


@dataclass
class ToolPolicy:
    """Glob-style policy for namespaced tool names.

    ``allowed=None`` means "everything not denied"; ``denied`` wins over
    ``allowed``.  Dangerous tools and tools listed in ``require_approval``
    need a human grant by default.
    """

    allowed: set[str] | None = None
    denied: set[str] = field(default_factory=set)
    require_approval: set[str] = field(default_factory=set)
    dangerous: set[str] = field(default_factory=set)
    require_approval_default: bool = False
    allow_output_schema: bool = True
    # Eagerly discover connections when the platform reloads (default matches
    # ConnectionConfig.eager and lifecycle.reload).
    eager: bool = True

    def _matches(self, name: str, patterns: set[str]) -> bool:
        return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)

    def allows(self, name: str) -> bool:
        if self._matches(name, self.denied):
            return False
        if self.allowed is not None and not self._matches(name, self.allowed):
            return False
        return True

    def needs_approval(self, name: str, *, dangerous: bool = False) -> bool:
        if dangerous or self._matches(name, self.require_approval):
            return True
        return self.require_approval_default

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": sorted(self.allowed or []),
            "denied": sorted(self.denied),
            "require_approval": sorted(self.require_approval),
            "dangerous": sorted(self.dangerous),
            "require_approval_default": self.require_approval_default,
            "allow_output_schema": self.allow_output_schema,
            "eager": self.eager,
        }


class PolicyEngine:
    def __init__(self, policy: ToolPolicy | None = None) -> None:
        self.policy = policy or ToolPolicy()
        self._audit: list[PolicyDecision] = []

    def check(
        self,
        tool_name: str,
        *,
        dangerous: bool = False,
        estimated_tokens: int = 0,
        estimated_cost: float = 0.0,
    ) -> PolicyDecision:
        reasons: list[str] = []
        if not self.policy.allows(tool_name):
            reasons.append("tool is denied by policy")
        else:
            reasons.append("tool is allowed")
        requires = self.policy.needs_approval(tool_name, dangerous=dangerous)
        if requires:
            reasons.append("tool requires explicit approval")
        if not self.policy.allows(tool_name):
            decision = PolicyDecision(
                allowed=False,
                requires_approval=False,
                reasons=reasons,
                policy_id="policy",
            )
        else:
            decision = PolicyDecision(
                allowed=True,
                requires_approval=requires,
                reasons=reasons,
                policy_id="policy",
            )
        self._audit.append(decision)
        return decision

    def check_tool(self, tool: Any) -> PolicyDecision:
        name = str(getattr(tool, "qualified_name", None) or getattr(tool, "name", "") or "")
        return self.check(
            name,
            dangerous=bool(
                getattr(tool, "destructive", getattr(tool, "is_dangerous", lambda: False)())
            ),
            estimated_tokens=estimate_input_tokens(getattr(tool, "arguments", {}) or {}),
        )

    @property
    def decisions(self) -> list[PolicyDecision]:
        return list(self._audit)


@dataclass
class BudgetLimits:
    max_tool_calls: int = 1000
    max_tokens: int = 200_000
    max_spend_usd: float = 5.0
    max_duration_s: float = 600.0


@dataclass
class BudgetDecision:
    allowed: bool
    requires_approval: bool = False
    reason: str = ""
    remaining: dict[str, float] = field(default_factory=dict)


class BudgetGovernor:
    """Hard limits plus a soft-threshold approval path.

    ``assess`` is pure and can be called before a tool starts.  ``record``
    commits actual usage.  A single override is allowed per grant so a host
    can ask once and continue without permanently raising the ceiling.
    """

    def __init__(
        self,
        limits: BudgetLimits | None = None,
        *,
        soft_tool_calls: int | None = None,
        soft_tokens: int | None = None,
        soft_spend_usd: float | None = None,
    ) -> None:
        self.limits = limits or BudgetLimits()
        self.soft_tool_calls = soft_tool_calls or max(1, int(self.limits.max_tool_calls * 0.8))
        self.soft_tokens = soft_tokens or max(1, int(self.limits.max_tokens * 0.8))
        self.soft_spend_usd = soft_spend_usd or max(0.0, self.limits.max_spend_usd * 0.8)
        self.tool_calls = 0
        self.tokens = 0
        self.spend_usd = 0.0
        self.started_at = time.perf_counter()
        self._overrides = 0
        self._lock = asyncio.Lock()

    @property
    def elapsed_s(self) -> float:
        return time.perf_counter() - self.started_at

    def remaining(self) -> dict[str, float]:
        return {
            "tool_calls": max(0, self.limits.max_tool_calls - self.tool_calls),
            "tokens": max(0, self.limits.max_tokens - self.tokens),
            "spend_usd": max(0.0, self.limits.max_spend_usd - self.spend_usd),
            "duration_s": max(0.0, self.limits.max_duration_s - self.elapsed_s),
        }

    def assess(
        self,
        *,
        estimated_tokens: int = 0,
        estimated_cost: float = 0.0,
        estimated_duration_s: float = 0.0,
        override: bool = False,
    ) -> BudgetDecision:
        if override:
            self._overrides += 1
        if self.elapsed_s + estimated_duration_s > self.limits.max_duration_s:
            return BudgetDecision(
                False, False, "duration limit would be exceeded", self.remaining()
            )
        if self.tool_calls + 1 > self.limits.max_tool_calls:
            return BudgetDecision(
                False, False, "tool-call limit would be exceeded", self.remaining()
            )
        if self.tokens + estimated_tokens > self.limits.max_tokens:
            return BudgetDecision(False, False, "token limit would be exceeded", self.remaining())
        if self.spend_usd + estimated_cost > self.limits.max_spend_usd:
            return BudgetDecision(False, False, "spend limit would be exceeded", self.remaining())

        soft = (
            self.tool_calls + 1 >= self.soft_tool_calls
            or self.tokens + estimated_tokens >= self.soft_tokens
            or self.spend_usd + estimated_cost >= self.soft_spend_usd
        )
        if soft:
            return BudgetDecision(
                True,
                requires_approval=True,
                reason="approaching a soft budget threshold",
                remaining=self.remaining(),
            )
        return BudgetDecision(True, False, "within budget", self.remaining())

    def check(self, **kwargs: Any) -> BudgetDecision:
        return self.assess(**kwargs)

    def record(self, *, tokens: int, cost_usd: float, duration_s: float = 0.0) -> None:
        self.tool_calls += 1
        self.tokens += max(0, int(tokens))
        self.spend_usd += max(0.0, float(cost_usd))
        # elapsed_s is wall-clock since construction, so the call duration is
        # already accounted for; adjusting the clock here would double-count
        # or silently hide time from the governor.

    async def guarded_call(self, fn, **kwargs: Any) -> Any:
        decision = self.assess(**kwargs)
        if not decision.allowed:
            raise BudgetExceeded(
                decision.reason or "budget exceeded",
                self.tokens,
                kwargs.get("estimated_tokens", 0),
                scope="global",
            )
        if decision.requires_approval:
            raise ApprovalRequired("budget", decision.reason)
        result = await fn()
        self.record(
            tokens=int(kwargs.get("actual_tokens", kwargs.get("estimated_tokens", 0))),
            cost_usd=float(kwargs.get("actual_cost", kwargs.get("estimated_cost", 0.0))),
            duration_s=float(kwargs.get("duration_s", 0.0)),
        )
        return result

    def snapshot(self) -> dict[str, Any]:
        return {
            "limits": {
                "max_tool_calls": self.limits.max_tool_calls,
                "max_tokens": self.limits.max_tokens,
                "max_spend_usd": self.limits.max_spend_usd,
                "max_duration_s": self.limits.max_duration_s,
            },
            "used": {
                "tool_calls": self.tool_calls,
                "tokens": self.tokens,
                "spend_usd": round(self.spend_usd, 10),
                "duration_s": round(self.elapsed_s, 3),
            },
            "remaining": self.remaining(),
            "overrides": self._overrides,
        }


class RateLimiter:
    """Token-bucket style per-server limiter; ``rate=0`` means unlimited."""

    def __init__(self, rate_per_second: float | None, *, burst: int | None = None) -> None:
        self.rate = max(0.0, float(rate_per_second or 0.0))
        self.capacity = max(1, int(burst if burst is not None else (1 if self.rate else 0)))
        self._tokens = float(self.capacity)
        self._updated = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, *, tokens: int = 1) -> None:
        if self.rate <= 0 or tokens <= 0:
            return
        while True:
            async with self._lock:
                now = time.monotonic()
                self._tokens = min(
                    float(self.capacity),
                    self._tokens + (now - self._updated) * self.rate,
                )
                self._updated = now
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return
                wait = (tokens - self._tokens) / self.rate
            await asyncio.sleep(max(0.0, wait))


@dataclass
class ApprovalRequest:
    approval_id: str
    tool: str
    args: dict[str, Any]
    reason: str
    risk: str = "medium"
    created_at: float = field(default_factory=time.time)
    expires_at: float | None = None
    approved: bool = False
    approved_by: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "approval_id": self.approval_id,
            "tool": self.tool,
            "args": self.args,
            "reason": self.reason,
            "risk": self.risk,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "approved": self.approved,
            "approved_by": self.approved_by,
        }


Hook = Callable[[ApprovalRequest], bool | Awaitable[bool]]


class ApprovalManager:
    """Approval gate that can auto-approve, use a host hook, or require a grant.

    A host that cannot show a UI should use ``auto_approve`` only for tests or
    trusted local workflows.  Manual mode is the default for dangerous tools.
    """

    def __init__(
        self,
        *,
        mode: str = "manual",
        auto_approve: set[str] | None = None,
        hook: Hook | None = None,
        timeout_s: float = 300.0,
    ) -> None:
        if mode not in {"auto", "manual", "hook"}:
            raise ValueError("mode must be auto, manual, or hook")
        self.mode = mode
        self.auto_approve = set(auto_approve or ())
        self.hook = hook
        self.timeout_s = timeout_s
        self.pending: dict[str, ApprovalRequest] = {}

    async def ensure(
        self,
        tool: str,
        args: dict[str, Any],
        reason: str,
        *,
        risk: str = "medium",
        approval_id: str | None = None,
    ) -> ApprovalRequest:
        if approval_id:
            request = self.pending.get(approval_id)
            if request is None:
                raise ApprovalRequired(approval_id, "unknown approval id")
            if not request.approved:
                raise ApprovalRequired(approval_id, request.reason)
            if request.expires_at and time.time() > request.expires_at:
                raise ApprovalRequired(approval_id, "approval expired")
            return request

        if self.mode == "auto" or tool in self.auto_approve:
            request = ApprovalRequest(
                approval_id=f"auto_{uuid.uuid4().hex[:12]}",
                tool=tool,
                args=args,
                reason=reason,
                risk="low",
                approved=True,
                approved_by="auto",
            )
            return request

        request = ApprovalRequest(
            approval_id=f"appr_{uuid.uuid4().hex[:12]}",
            tool=tool,
            args=args,
            reason=reason,
            risk=risk,
            expires_at=time.time() + self.timeout_s,
        )
        self.pending[request.approval_id] = request
        if self.hook is not None:
            decision = self.hook(request)
            if asyncio.iscoroutine(decision) or isinstance(decision, Awaitable):
                decision = await decision
            if decision:
                request.approved = True
                request.approved_by = "hook"
                return request
        raise ApprovalRequired(request.approval_id, request.reason)

    def respond(self, approval_id: str, approved: bool, *, by: str = "operator") -> ApprovalRequest:
        request = self.pending.get(approval_id)
        if request is None:
            raise KeyError(approval_id)
        request.approved = bool(approved)
        request.approved_by = by
        return request

    def deny(self, approval_id: str, *, by: str = "operator") -> ApprovalRequest:
        return self.respond(approval_id, False, by=by)


class AuditLog:
    """Redacted JSONL audit log with in-memory replay support."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else None
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events: list[dict[str, Any]] = []

    def append(self, event_type: str, *, actor: str = "moon", **fields: Any) -> dict[str, Any]:
        from .redaction import redact_mapping

        event = {
            "ts": time.time(),
            "event": event_type,
            "actor": actor,
            **redact_mapping(fields),
        }
        self.events.append(event)
        if self.path is not None:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")
        return event

    def read(self) -> list[dict[str, Any]]:
        if self.path is None:
            return list(self.events)
        out: list[dict[str, Any]] = []
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return out
