"""Tool and MCP platform: registry, policy, budget, lifecycle, observability.

Quick start::

    from advanced_platform import PlatformRuntime, MCPServerConfig
    rt = PlatformRuntime(
        {"srv": MCPServerConfig(name="srv", command=["python", "server.py"], enabled=True)}
    )
    await rt.start()
    result = await rt.call("srv__tool", {"key": "value"})
    await rt.shutdown()

Namespacing is always ``server__tool``.  Never build that string by hand for
discovered tools; ``registry.tool_names()`` is the source of truth.
"""

from .errors import (
    ApprovalRequired,
    BudgetExceeded,
    ClarificationRequired,
    ErrorPhase,
    ToolConflictError,
    ToolError,
)
from .observability import (
    Metrics,
    Span,
    Trace,
    Tracer,
    estimate_cost_usd,
    estimate_tokens,
    summary_from_spans,
)
from .platform import MultiBridge, PlatformRuntime
from .policy import (
    ApprovalManager,
    ApprovalRequest,
    AuditLog,
    BudgetDecision,
    BudgetGovernor,
    BudgetLimits,
    PolicyDecision,
    PolicyEngine,
    RateLimiter,
    ToolPolicy,
)
from .registry import (
    MCPServerConfig,
    MockBridge,
    ToolBridge,
    ToolSpec,
    ToolRegistry,
    namespaced,
)
from .schemas import validate_tool_arguments, validate_tool_output
from .stdio_bridge import HTTPBridge, StdioBridge, build_bridge
from .lifecycle import ToolLifecycle, load_connections, normalize_connections

__version__ = "1.0.0"

__all__ = [
    "ApprovalManager",
    "ApprovalRequired",
    "ApprovalRequest",
    "AuditLog",
    "ClarificationRequired",
    "BudgetDecision",
    "BudgetExceeded",
    "BudgetGovernor",
    "BudgetLimits",
    "ErrorPhase",
    "HTTPBridge",
    "Metrics",
    "MCPServerConfig",
    "MultiBridge",
    "MockBridge",
    "PolicyDecision",
    "PolicyEngine",
    "PlatformRuntime",
    "RateLimiter",
    "Span",
    "StdioBridge",
    "ToolBridge",
    "ToolConflictError",
    "ToolError",
    "ToolLifecycle",
    "ToolPolicy",
    "ToolRegistry",
    "ToolSpec",
    "Trace",
    "Tracer",
    "build_bridge",
    "estimate_cost_usd",
    "estimate_tokens",
    "load_connections",
    "namespaced",
    "normalize_connections",
    "summary_from_spans",
    "validate_tool_arguments",
    "validate_tool_output",
]
