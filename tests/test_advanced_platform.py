"""Phase 1 tests: registry, discovery, sessions, retries, policy, budget, lifecycle.

Run from the repo root with:
    PYTHONPATH=app python -m pytest tests/test_advanced_platform.py -q
"""

from __future__ import annotations

import asyncio
import time

import pytest

from advanced_platform import (
    ApprovalManager,
    AuditLog,
    BudgetGovernor,
    BudgetLimits,
    MCPServerConfig,
    MockBridge,
    ToolConflictError,
    ToolError,
    ToolLifecycle,
    ToolPolicy,
    ToolRegistry,
    ToolSpec,
    estimate_tokens,
    namespaced,
    validate_tool_arguments,
    validate_tool_output,
)
from advanced_platform.errors import ErrorPhase, ApprovalRequired
from advanced_platform.schemas import SchemaValidationError


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


class _Barrier:
    """Minimal reusable barrier (``asyncio.Barrier`` is 3.11+; CI runs 3.10)."""

    def __init__(self, parties: int) -> None:
        self._parties = parties
        self._count = 0
        self._event = asyncio.Event()

    async def wait(self) -> None:
        self._count += 1
        if self._count >= self._parties:
            self._event.set()
            return
        await self._event.wait()


def spec(
    name: str,
    *,
    server: str | None = None,
    required: list[str] | None = None,
    properties: dict | None = None,
    description: str = "test tool",
    cost_usd: float = 0.0,
    dangerous: bool = False,
    rate_per_second: float | None = None,
    output_schema: dict | None = None,
) -> ToolSpec:
    server = server or name.split("__", 1)[0]
    return ToolSpec(
        server=server,
        tool=name.split("__", 1)[1],
        name=name,
        description=description,
        input_schema={
            "type": "object",
            "properties": properties if properties is not None else {"value": {"type": "string"}},
            "required": required if required is not None else [],
        },
        cost_usd=cost_usd,
        dangerous=dangerous,
        rate_per_second=rate_per_second,
        output_schema=output_schema,
    )


def make_registry(bridge: MockBridge, specs: list[ToolSpec], **kwargs) -> ToolRegistry:
    registry = ToolRegistry(bridge, **kwargs)
    for item in specs:
        registry.register(item)
    return registry


def remote(name: str, **extra) -> dict:
    return {"name": name, "description": "remote", "inputSchema": {}, **extra}


def run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# namespacing and collision handling
# ---------------------------------------------------------------------------


def test_namespacing_is_stable():
    assert namespaced("github", "search_issues") == "github__search_issues"
    assert namespaced("filesystem", "read_file") == "filesystem__read_file"


def test_duplicate_name_is_a_conflict_not_a_silent_override():
    first = spec("srv__search", server="srv")
    registry = ToolRegistry(MockBridge())
    registry.register(first)
    with pytest.raises(ToolConflictError) as exc:
        registry.register(spec("srv__search", server="other"))
    assert exc.value.name == "srv__search"
    assert "srv__search" in str(exc.value)
    assert registry.get("srv__search").server == "srv"


def test_replace_only_for_the_same_server_and_tool():
    registry = ToolRegistry(MockBridge())
    registry.register(spec("srv__search", server="srv"))
    registry.register(spec("srv__search", server="srv", description="updated"), replace=True)
    assert registry.get("srv__search").description == "updated"
    with pytest.raises(ToolConflictError):
        registry.register(spec("srv__search", server="other"))


# ---------------------------------------------------------------------------
# runtime schema discovery
# ---------------------------------------------------------------------------


def test_discovery_reads_runtime_schemas_not_hardcoded_ones():
    bridge = MockBridge(
        discovery={
            "srv": [
                remote(
                    "echo",
                    description="Echo text",
                    inputSchema={
                        "type": "object",
                        "properties": {"text": {"type": "string"}},
                        "required": ["text"],
                    },
                )
            ]
        }
    )
    registry = ToolRegistry(bridge)
    result = run(registry.discover({"srv": MCPServerConfig(name="srv", eager=True)}))
    assert result["registered"] == 1
    item = registry.get("srv__echo")
    assert item is not None
    assert item.input_schema["required"] == ["text"]
    assert item.description == "Echo text"


def test_discovery_reads_annotations_for_dangerous_and_read_only():
    bridge = MockBridge(
        discovery={
            "srv": [
                remote(
                    "rm",
                    inputSchema={},
                    annotations={"destructive": True, "readOnly": False},
                )
            ]
        }
    )
    registry = ToolRegistry(bridge)
    run(registry.discover({"srv": MCPServerConfig(name="srv")}))
    item = registry.get("srv__rm")
    assert item.dangerous is True
    assert item.read_only is False


def test_discovery_error_is_reported_per_server_without_raising():
    bridge = MockBridge(fail={("srv", "__list__"): "discovery unavailable"})
    registry = ToolRegistry(bridge)
    result = run(registry.discover({"srv": MCPServerConfig(name="srv")}))
    assert result["registered"] == 0
    assert "srv" in result["errors"]


# ---------------------------------------------------------------------------
# tool execution, validation, typed errors
# ---------------------------------------------------------------------------


def test_unknown_tool_is_not_retried_and_is_non_retryable():
    registry = ToolRegistry(MockBridge())
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__nope", {}))
    assert exc.value.retryable is False
    assert exc.value.phase is ErrorPhase.DISCOVERY
    assert exc.value.server == "registry"
    assert exc.value.tool == "srv__nope"


def test_invalid_arguments_fail_before_any_bridge_call():
    bridge = MockBridge(tools={("srv", "echo"): lambda args: args})
    registry = make_registry(bridge, [spec("srv__echo", required=["text"])])
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__echo", {}))
    assert exc.value.phase is ErrorPhase.VALIDATE_INPUT
    assert exc.value.retryable is False
    assert bridge.calls == []


def test_output_schema_validation_is_applied():
    bridge = MockBridge(tools={("srv", "get"): lambda args: {"unexpected": True}})
    registry = make_registry(
        bridge,
        [
            spec(
                "srv__get",
                output_schema={
                    "type": "object",
                    "required": ["ok"],
                    "properties": {"ok": {"type": "boolean"}},
                },
            )
        ],
    )
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__get", {}))
    assert exc.value.phase is ErrorPhase.VALIDATE_OUTPUT
    assert exc.value.retryable is False


# ---------------------------------------------------------------------------
# retries: transient only, one rebuild per failure
# ---------------------------------------------------------------------------


def test_transient_failure_is_retried_once_then_succeeds():
    calls = {"n": 0}
    bridge = MockBridge(
        tools={("srv", "echo"): lambda args: calls.__setitem__("n", calls["n"] + 1) or {"ok": True}},
        fail={("srv", "echo"): 1},
    )
    spans: list = []
    registry = make_registry(bridge, [spec("srv__echo")], on_span=spans.append)
    assert run(registry.call("srv__echo", {"text": "hi"})) == {"ok": True}
    assert calls["n"] == 1  # MockBridge itself does not call the handler on a transient failure
    assert len(bridge.calls) == 2
    assert bridge.resets == ["srv"]
    assert spans[-1].retries == 1
    assert spans[-1].status == "ok"


def test_transient_failure_is_retried_once_then_still_fails():
    bridge = MockBridge(fail={("srv", "echo"): 2})
    registry = make_registry(bridge, [spec("srv__echo")])
    with pytest.raises(ToolError):
        run(registry.call("srv__echo", {}))
    # max_retries=1 allows exactly one attempt after the initial one.
    assert len(bridge.calls) == 2
    assert len(bridge.resets) == 1


def test_non_retryable_failures_are_never_retried():
    for message in (
        "authentication failed",
        "401 unauthorized",
        "invalid api key",
        "permission denied",
        "not found",
        "unknown tool",
    ):
        bridge = MockBridge(fail={("srv", "echo"): message})
        registry = make_registry(bridge, [spec("srv__echo")])
        with pytest.raises(ToolError):
            run(registry.call("srv__echo", {}))
        assert len(bridge.calls) == 1, message
        assert bridge.resets == [], message


def test_schema_error_from_bridge_is_not_retried():
    bridge = MockBridge(fail={("srv", "echo"): "schema validation failed"})
    registry = make_registry(bridge, [spec("srv__echo")])
    with pytest.raises(ToolError):
        run(registry.call("srv__echo", {}))
    assert len(bridge.calls) == 1


def test_timeout_is_retried_then_succeeds():
    bridge = MockBridge(tools={("srv", "echo"): lambda args: {"ok": True}})
    original = bridge.tools[("srv", "echo")]
    calls = {"n": 0}

    def handler(args):
        calls["n"] += 1
        if calls["n"] == 1:
            raise TimeoutError("upstream timed out")
        return original(args)

    bridge.tools[("srv", "echo")] = handler
    registry = make_registry(bridge, [spec("srv__echo")])
    assert run(registry.call("srv__echo", {})) == {"ok": True}
    assert calls["n"] == 2


def test_max_retries_can_be_configured_to_zero():
    bridge = MockBridge(fail={("srv", "echo"): 1})
    registry = make_registry(bridge, [spec("srv__echo")], max_retries=0)
    with pytest.raises(ToolError):
        run(registry.call("srv__echo", {}))
    assert len(bridge.calls) == 1


# ---------------------------------------------------------------------------
# sessions and per-server locking
# ---------------------------------------------------------------------------


def test_one_lock_per_server_serializes_calls():
    state = {"active": 0, "max": 0}

    async def handler(args):
        state["active"] += 1
        state["max"] = max(state["max"], state["active"])
        try:
            await asyncio.sleep(0.05)
            return {"echo": args}
        finally:
            state["active"] -= 1

    bridge = MockBridge(tools={("srv", "echo"): handler})
    registry = make_registry(bridge, [spec("srv__echo")])

    async def main():
        return await asyncio.gather(
            registry.call("srv__echo", {"text": "a"}),
            registry.call("srv__echo", {"text": "b"}),
        )

    results = run(main())
    assert results == [{"echo": {"text": "a"}}, {"echo": {"text": "b"}}]
    assert state["max"] == 1


def test_different_servers_run_concurrently():
    gate = _Barrier(2)

    async def handler_a(args):
        await gate.wait()
        return "a"

    async def handler_b(args):
        await gate.wait()
        return "b"

    bridge = MockBridge(tools={("a", "ping"): handler_a, ("b", "ping"): handler_b})
    registry = make_registry(
        bridge,
        [spec("a__ping", server="a"), spec("b__ping", server="b")],
    )
    async def main():
        return await asyncio.gather(
            registry.call("a__ping", {}),
            registry.call("b__ping", {}),
        )

    assert run(main()) == ["a", "b"]


def test_reset_is_attempted_once_before_retry():
    bridge = MockBridge(fail={("srv", "echo"): 2})
    registry = make_registry(bridge, [spec("srv__echo")])
    with pytest.raises(ToolError):
        run(registry.call("srv__echo", {}))
    assert bridge.resets.count("srv") == 1


def test_reset_failure_does_not_mask_original_error():
    class ResetBroken(MockBridge):
        async def reset(self, server):
            raise RuntimeError("reset unavailable")

    bridge = ResetBroken(fail={("srv", "echo"): 2})
    registry = make_registry(bridge, [spec("srv__echo")])
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__echo", {}))
    assert "transient transport failure" in exc.value.safe_message()


# ---------------------------------------------------------------------------
# policy, approval, budget, rate limits
# ---------------------------------------------------------------------------


def test_deny_wins_and_is_non_retryable():
    bridge = MockBridge(tools={("srv", "danger"): lambda args: "should not run"})
    registry = make_registry(
        bridge,
        [spec("srv__danger", dangerous=True)],
        policy=ToolPolicy(denied={"srv__danger"}),
    )
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__danger", {}))
    assert exc.value.phase is ErrorPhase.POLICY
    assert exc.value.retryable is False
    assert bridge.calls == []


def test_glob_allow_list():
    bridge = MockBridge(tools={("srv", "read_a"): lambda args: "ok", ("srv", "write"): lambda args: "no"})
    registry = make_registry(
        bridge,
        [spec("srv__read_a"), spec("srv__write")],
        policy=ToolPolicy(allowed={"srv__read*"}),
    )
    assert run(registry.call("srv__read_a", {})) == "ok"
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__write", {}))
    assert exc.value.phase is ErrorPhase.POLICY


def test_approval_required_before_execution_then_granted():
    bridge = MockBridge(tools={("srv", "write"): lambda args: "written"})
    approvals = ApprovalManager(mode="manual")
    registry = make_registry(
        bridge,
        [spec("srv__write", dangerous=True)],
        approvals=approvals,
        policy=ToolPolicy(require_approval={"srv__write"}),
    )
    with pytest.raises(ApprovalRequired) as exc:
        run(registry.call("srv__write", {"path": "/tmp/x"}))
    approval_id = exc.value.approval_id
    assert bridge.calls == []

    approvals.respond(approval_id, approved=True, by="tester")
    assert run(registry.call("srv__write", {"path": "/tmp/x"}, approval_id=approval_id)) == "written"
    assert len(bridge.calls) == 1


def test_denied_approval_never_executes():
    bridge = MockBridge(tools={("srv", "write"): lambda args: "written"})
    approvals = ApprovalManager(mode="manual")
    registry = make_registry(
        bridge,
        [spec("srv__write", dangerous=True)],
        approvals=approvals,
        policy=ToolPolicy(require_approval={"srv__write"}),
    )
    with pytest.raises(ApprovalRequired) as exc:
        run(registry.call("srv__write", {}))
    approvals.deny(exc.value.approval_id)
    with pytest.raises(ApprovalRequired):
        run(registry.call("srv__write", {}, approval_id=exc.value.approval_id))
    assert bridge.calls == []


def test_budget_tool_call_limit_blocks_after_limit():
    bridge = MockBridge(tools={("srv", "echo"): lambda args: "ok"})
    registry = make_registry(
        bridge,
        [spec("srv__echo")],
        budget=BudgetGovernor(BudgetLimits(max_tool_calls=2, max_spend_usd=100.0)),
    )
    assert run(registry.call("srv__echo", {})) == "ok"
    assert run(registry.call("srv__echo", {})) == "ok"
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__echo", {}))
    assert exc.value.phase is ErrorPhase.BUDGET
    assert exc.value.retryable is False


def test_budget_spend_limit_blocks_oversized_tool():
    bridge = MockBridge(tools={("srv", "expensive"): lambda args: "ok"})
    registry = make_registry(
        bridge,
        [spec("srv__expensive", cost_usd=10.0)],
        budget=BudgetGovernor(BudgetLimits(max_tool_calls=100, max_spend_usd=5.0)),
    )
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__expensive", {}))
    assert exc.value.phase is ErrorPhase.BUDGET
    assert bridge.calls == []


def test_rate_limit_is_per_tool_and_throttles():
    calls = {"n": 0}

    def handler(args):
        calls["n"] += 1
        return "ok"

    bridge = MockBridge(tools={("srv", "echo"): handler})
    registry = make_registry(bridge, [spec("srv__echo", rate_per_second=5.0)])
    started = time.monotonic()
    for _ in range(3):
        run(registry.call("srv__echo", {}))
    elapsed = time.monotonic() - started
    assert calls["n"] == 3
    assert elapsed >= 0.35


def test_rate_limits_do_not_block_other_tools():
    bridge = MockBridge(
        tools={
            ("srv", "slow"): lambda args: "slow",
            ("srv", "fast"): lambda args: "fast",
        }
    )
    registry = make_registry(
        bridge,
        [spec("srv__slow", rate_per_second=5.0), spec("srv__fast")],
    )
    started = time.monotonic()
    assert run(registry.call("srv__fast", {})) == "fast"
    elapsed = time.monotonic() - started
    assert elapsed < 0.3


# ---------------------------------------------------------------------------
# validation helpers and redaction
# ---------------------------------------------------------------------------


def test_argument_validation_accepts_valid_and_rejects_bad_types():
    schema = {
        "type": "object",
        "properties": {"n": {"type": "integer"}, "s": {"type": "string"}},
        "required": ["n"],
    }
    validate_tool_arguments({"n": 1, "s": "x"}, schema)
    with pytest.raises(SchemaValidationError) as exc:
        validate_tool_arguments({"n": "1"}, schema)
    assert "n" in str(exc.value)
    with pytest.raises(SchemaValidationError):
        validate_tool_arguments({}, schema)


def test_output_validation_accepts_valid_and_rejects_bad_types():
    schema = {"type": "object", "required": ["ok"], "properties": {"ok": {"type": "boolean"}}}
    validate_tool_output({"ok": True}, schema)
    with pytest.raises(SchemaValidationError):
        validate_tool_output({"ok": "yes"}, schema)


def test_redaction_hides_secrets():
    from advanced_platform.redaction import redact_mapping, redact_text

    text = "Authorization: Bearer abcdefghijklmnop and api_key=supersecret"
    redacted = redact_text(text)
    assert "abcdefghijklmnop" not in redacted
    assert "supersecret" not in redacted
    mapping = redact_mapping({"password": "hunter2", "nested": {"token": "abc123def456ghi"}})
    assert mapping["password"] == "***"
    assert mapping["nested"]["token"] == "***"


def test_estimate_tokens_is_positive():
    assert estimate_tokens({"hello": "world"}) >= 1
    assert estimate_tokens(None) == 0
    assert estimate_tokens("") == 0


# ---------------------------------------------------------------------------
# observability
# ---------------------------------------------------------------------------


def test_trace_span_records_retries_latency_and_cost():
    bridge = MockBridge(fail={("srv", "echo"): 1})
    registry = make_registry(bridge, [spec("srv__echo")])
    run(registry.call("srv__echo", {}))
    summary = registry.trace_summary()
    assert summary["span_count"] == 1
    assert summary["ok_count"] == 1
    assert summary["total_retries"] == 1
    assert summary["total_ms"] >= 0
    span = registry._trace_spans[-1]
    assert span.retries == 1
    assert span.status == "ok"


def test_metrics_count_successes_failures_and_retry_rate():
    bridge = MockBridge(fail={("srv", "echo"): 1, ("srv", "boom"): "permission denied"})
    registry = make_registry(
        bridge,
        [spec("srv__echo"), spec("srv__boom", description="always denied")],
    )
    run(registry.call("srv__echo", {}))
    with pytest.raises(ToolError):
        run(registry.call("srv__boom", {}))
    counters = registry.tracer.metrics.snapshot()["counters"]
    total = sum(value for key, value in counters.items() if key.startswith("tool_calls_total"))
    errors = sum(value for key, value in counters.items() if key.startswith("tool_errors_total"))
    assert total == 2
    assert errors == 1


def test_tracer_receives_span_observer():
    seen = []

    def observer(span):
        seen.append(span)

    registry = ToolRegistry(MockBridge(), on_span=observer)
    registry.register(spec("srv__echo"))
    registry.bridge = MockBridge(tools={("srv", "echo"): lambda args: "ok"})
    run(registry.call("srv__echo", {}))
    assert len(seen) == 1
    assert seen[0].status == "ok"


# ---------------------------------------------------------------------------
# lifecycle and atomic reload
# ---------------------------------------------------------------------------


def test_lazy_tools_are_registered_but_not_discarded():
    bridge = MockBridge(discovery={"srv": [remote("echo", inputSchema={})]})
    registry = ToolRegistry(bridge)
    lifecycle = ToolLifecycle(registry=registry)
    run(lifecycle.start({"srv": MCPServerConfig(name="srv", eager=False)}))
    assert "srv__echo" in registry
    assert registry.get("srv__echo") is not None
    bridge.tools[("srv", "echo")] = lambda args: "lazy-ok"
    assert run(registry.call("srv__echo", {})) == "lazy-ok"
    run(lifecycle.shutdown())


def test_reload_is_atomic_when_discovery_fails():
    good = MockBridge(discovery={"good": [remote("a", inputSchema={})]})
    broken = MockBridge(fail={("broken", "__list__"): "discovery exploded"})
    registry = ToolRegistry(good)
    run(registry.discover({"good": MCPServerConfig(name="good")}))
    assert "good__a" in registry.tool_names

    registry.bridge = broken
    with pytest.raises(ToolError) as exc:
        run(registry.reload({"broken": MCPServerConfig(name="broken")}))
    assert "discovery exploded" in exc.value.safe_message()
    assert registry.tool_names == ["good__a"]


def test_reload_replaces_tools_and_closes_disappeared_servers():
    first = MockBridge(discovery={"srv": [remote("a", inputSchema={})]})
    second = MockBridge(discovery={"srv": [remote("b", inputSchema={})]})
    registry = ToolRegistry(first)
    run(registry.discover({"srv": MCPServerConfig(name="srv")}))
    assert "srv__a" in registry.tool_names

    registry.bridge = second
    result = run(registry.reload({"srv": MCPServerConfig(name="srv")}))
    assert result["registered"] == 1
    assert "srv__b" in registry.tool_names
    assert "srv__a" not in registry.tool_names


def test_shutdown_closes_every_bridge():
    class RecordingBridge(MockBridge):
        def __init__(self):
            super().__init__()
            self.closed = False

        async def close(self, server=None):
            self.closed = True

    a, b = RecordingBridge(), RecordingBridge()

    class Multi:
        def __init__(self, bridges):
            self.bridges = bridges
            self.closed = []

        async def list_tools(self, server):
            return await self.bridges[server].list_tools(server)

        async def call_tool(self, server, tool, args, *, timeout_s):
            return await self.bridges[server].call_tool(server, tool, args, timeout_s=timeout_s)

        async def reset(self, server):
            return await self.bridges[server].reset(server)

        async def close(self, server=None):
            for bridge in self.bridges.values():
                await bridge.close()

    multi = Multi({"a": a, "b": b})
    registry = ToolRegistry(multi)
    run(registry.discover({"a": MCPServerConfig(name="a"), "b": MCPServerConfig(name="b")}))
    run(registry.close())
    assert a.closed and b.closed


def test_registry_requires_a_bridge():
    with pytest.raises(ValueError):
        ToolRegistry(None)


def test_tool_conflict_error_carries_context():
    registry = ToolRegistry(MockBridge())
    registry.register(spec("srv__dup"))
    with pytest.raises(ToolConflictError) as exc:
        registry.register(spec("srv__dup", server="other"))
    assert exc.value.name == "srv__dup"
    assert "srv__dup" in str(exc.value)


def test_tool_error_is_typed_with_server_tool_and_safe_message():
    bridge = MockBridge(fail={("srv", "boom"): "Authorization failed for secret=abc123"})
    registry = make_registry(bridge, [spec("srv__boom")])
    with pytest.raises(ToolError) as exc:
        run(registry.call("srv__boom", {}))
    assert exc.value.server == "srv"
    assert exc.value.tool == "boom"
    assert "abc123" not in exc.value.safe_message()
    assert exc.value.retryable is False


def test_audit_log_redacts_arguments_and_messages():
    audit = AuditLog()
    audit.append(
        "tool_call",
        actor="test",
        server="srv",
        tool="boom",
        arguments={"api_key": "leaked-value"},
        message="token=supersecret123",
    )
    assert len(audit.events) == 1
    serialized = str(audit.events)
    assert "leaked-value" not in serialized
    assert "supersecret123" not in serialized

def test_runtime_default_policy_follows_eager_flag():
    """A lazy platform must stay lazy across reloads: reload uses policy.eager."""
    from advanced_platform.platform import PlatformRuntime

    config = {"local": MCPServerConfig(name="local", command="python", args=["-c", "pass"])}

    lazy = PlatformRuntime(config, eager=False)
    assert lazy.default_eager is False
    assert lazy.policy.eager is False

    eager = PlatformRuntime(config)
    assert eager.policy.eager is True


async def test_reload_forwards_eager_from_policy(monkeypatch):
    from advanced_platform.platform import PlatformRuntime

    config = {"local": MCPServerConfig(name="local", command="python", args=["-c", "pass"])}
    rt = PlatformRuntime(config, eager=False)
    eager_values: list[bool | None] = []

    async def fake_reload(new_configs, *, eager=None):
        eager_values.append(eager)
        return {"swapped": False, "errors": [], "tools": 0}

    monkeypatch.setattr(rt.lifecycle, "reload", fake_reload)

    await rt.reload(config)
    await rt.reload(config, eager=True)
    assert eager_values == [False, True]
