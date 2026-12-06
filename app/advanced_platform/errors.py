"""Typed tool errors, budget errors, and control-flow exceptions.

The rule from the platform brief: an error must carry ``server``, ``tool``,
``phase`` and a message safe to show a user.  Retries are a property of the
error, not a loop that blindly repeats whatever failed.
"""

from __future__ import annotations

from enum import Enum
from typing import Any


class ErrorPhase(str, Enum):
    DISCOVERY = "discovery"
    CONNECT = "connect"
    CALL = "call"
    VALIDATE_INPUT = "validate_input"
    EXECUTE = "execute"
    VALIDATE_OUTPUT = "validate_output"
    CLEANUP = "cleanup"
    POLICY = "policy"
    BUDGET = "budget"


class ToolError(Exception):
    """A tool failure with structured context and a safe message.

    ``retryable`` is intentionally explicit.  Auth, schema, permission and
    not-found failures are never retryable; only transport, timeout and
    server-reported transient failures are.
    """

    def __init__(
        self,
        server: str,
        tool: str,
        phase: ErrorPhase | str,
        message: str,
        *,
        retryable: bool = False,
        status_code: int | None = None,
        cause: BaseException | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.server = server
        self.tool = tool
        self.phase = ErrorPhase(phase) if isinstance(phase, str) else phase
        self.message = _safe_message(message)
        self.retryable = bool(retryable)
        self.status_code = status_code
        self.cause = cause
        self.metadata = dict(metadata or {})
        super().__init__(f"{self.error_id}: {self.message}")

    @property
    def error_id(self) -> str:
        return f"{self.server}__{self.tool}:{self.phase.value}"

    @property
    def non_retryable(self) -> bool:
        return not self.retryable

    def safe_message(self) -> str:
        """Message that may be surfaced in logs, UIs and approval prompts."""
        return self.message

    def to_dict(self) -> dict[str, Any]:
        return {
            "error_id": self.error_id,
            "server": self.server,
            "tool": self.tool,
            "phase": self.phase.value,
            "message": self.message,
            "retryable": self.retryable,
            "status_code": self.status_code,
            "metadata": self.metadata,
        }

    def __str__(self) -> str:  # keep the structured id first for grep-ability
        return self.message


class ToolConflictError(ToolError):
    """A namespaced name collision that policy refused to silently resolve."""

    def __init__(self, name: str, candidates: list[str]) -> None:
        super().__init__(
            server="registry",
            tool=name,
            phase=ErrorPhase.DISCOVERY,
            message=(
                f"tool name {name!r} collides with {len(candidates)} existing tool(s); "
                "use an explicit namespace or rename one server"
            ),
        )
        self.name = name
        self.candidates = candidates


class BudgetExceeded(Exception):
    """A time/token/tool-call/spend limit was reached."""

    def __init__(
        self,
        limit: str,
        used: float,
        requested: float = 0.0,
        *,
        scope: str = "global",
    ) -> None:
        self.limit = limit
        self.used = used
        self.requested = requested
        self.scope = scope
        super().__init__(
            f"budget exceeded: {scope} {limit} used={used} requested={requested}"
        )


class ApprovalRequired(Exception):
    """A policy decision requires a human approval that has not been granted."""

    def __init__(self, approval_id: str, summary: str) -> None:
        self.approval_id = approval_id
        self.summary = summary
        super().__init__(f"approval required: {summary}")


class ClarificationRequired(Exception):
    """The planner cannot make a safe, unambiguous decision without input."""

    def __init__(self, question: str, *, missing: list[str] | None = None) -> None:
        self.question = question
        self.missing = missing or []
        super().__init__(question)


class AmbiguousPlanError(Exception):
    """The planner produced no executable plan."""


def _safe_message(message: str) -> str:
    """Best-effort redaction of secrets embedded in an exception message."""
    try:
        from app.advanced_platform.redaction import redact_text

        return redact_text(str(message))
    except Exception:  # noqa: BLE001 - never mask an error because of masking
        return str(message)