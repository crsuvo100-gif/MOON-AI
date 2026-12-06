"""Tests for MCP tool exposure in the MOON-AI agent loop."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

from app.brain.mcp_tools import MCPBridge, MCPTool, _content_text, register_mcp_tools
from app.connector.gateway import ConnectionGateway, ConnectionRecord
from app.tools.registry import ToolRegistry


def _tool(registry: ToolRegistry, name: str) -> MCPTool:
    tool = registry.get(name)
    assert isinstance(tool, MCPTool), f"expected MCP tool {name!r}, got {tool!r}"
    return tool


class FakeBridge:
    def __init__(self, tools_by_connection: dict[str, list[dict]]):
        self._tools = tools_by_connection
        self.calls: list[tuple[str, str, dict]] = []

    async def list_tools(self, connections, name):
        return list(self._tools.get(name, []))

    async def call_tool(self, connections, name, tool, arguments):
        self.calls.append((name, tool, arguments))
        return {"content": [{"type": "text", "text": f"{name}/{tool}:{arguments.get('x', '')}"}]}


def _remote(name, description="remote"):
    return {"name": name, "description": description, "inputSchema": {"type": "object", "properties": {}}}


def _record(name: str):
    return ConnectionRecord(
        name=name,
        kind="mcp",
        url="stdio",
        transport="stdio",
        command=sys.executable,
        args=(),
        enabled=True,
    )


def test_content_text_extracts_and_serializes():
    assert _content_text({"content": [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]}) == "a\nb"
    assert _content_text({"result": {"content": [{"type": "text", "text": "nested"}]}}) == "nested"
    assert _content_text({"value": 3}) == '{"value": 3}'


def test_tool_execute_wraps_errors_and_text():
    async def ok(args):
        return {"content": [{"type": "text", "text": "ok"}]}

    async def bad(args):
        raise RuntimeError("boom")

    tool = MCPTool(connection="c", tool="t", name="t", description="d", input_schema={}, call=ok)
    assert asyncio.run(tool.execute(x=1)) == "ok"

    failing = MCPTool(connection="c", tool="t", name="t", description="d", input_schema={}, call=bad)
    out = asyncio.run(failing.execute(x=1))
    assert out.startswith("[mcp:t] error: boom")


def test_register_names_and_dangerous_flags():
    registry = ToolRegistry()
    bridge = FakeBridge({
        "alpha": [_remote("same"), _remote("github_pull_plugin")],
        "beta": [_remote("same")],
    })

    registered = asyncio.run(
        register_mcp_tools(
            registry,
            None,
            connections={"alpha": _record("alpha"), "beta": _record("beta")},
            bridge=bridge,
        )
    )

    assert set(registered) == {"mcp_alpha_same", "mcp_beta_same", "github_pull_plugin"}
    assert _tool(registry, "mcp_alpha_same").is_dangerous() is False
    assert _tool(registry, "github_pull_plugin").is_dangerous() is True
    assert _tool(registry, "mcp_beta_same").is_dangerous() is False


def test_register_avoids_builtin_name_collision():
    registry = ToolRegistry()
    builtin = MCPTool(
        connection="sqlite",
        tool="query",
        name="query",
        description="builtin",
        input_schema={},
        call=lambda args: asyncio.sleep(0, result=args),
    )
    registry.register(builtin)
    bridge = FakeBridge({"mcp": [_remote("query")]})

    registered = asyncio.run(
        register_mcp_tools(
            registry,
            None,
            connections={"mcp": _record("mcp")},
            bridge=bridge,
        )
    )

    assert registered == ["mcp_mcp_query"]
    assert registry.get("query") is builtin
    assert registry.get("mcp_mcp_query") is not None


class FlakyConnector:
    def __init__(self, failures: int):
        self.failures = failures
        self.calls = 0

    async def connect(self):
        return SimpleNamespace(ok=True)

    async def call_tool(self, tool, arguments):
        self.calls += 1
        if self.calls <= self.failures:
            return SimpleNamespace(ok=False, error="temporary")
        return SimpleNamespace(ok=True, data={"content": [{"type": "text", "text": "recovered"}]})

    async def close(self):
        return None


class FakeGateway:
    def __init__(self, first_failures: int = 1):
        self.first_failures = first_failures
        self.builds = 0

    def build_connector(self, record):
        self.builds += 1
        return FlakyConnector(self.first_failures if self.builds == 1 else 0)


def test_call_tool_retries_once_after_failure():
    async def scenario():
        gateway = FakeGateway()
        bridge = MCPBridge(gateway)
        try:
            result = await bridge.call_tool({"x": _record("x")}, "x", "t", {})
            return result, gateway.builds
        finally:
            await bridge.close()

    result, builds = asyncio.run(scenario())
    assert result == {"content": [{"type": "text", "text": "recovered"}]}
    assert builds == 2


def test_register_skips_unreachable_connections():
    class BrokenBridge(FakeBridge):
        async def list_tools(self, connections, name):
            if name == "broken":
                raise RuntimeError("server unavailable")
            return await super().list_tools(connections, name)

    registry = ToolRegistry()
    registered = asyncio.run(
        register_mcp_tools(
            registry,
            None,
            connections={"good": _record("good")},
            bridge=BrokenBridge({"good": [_remote("good")]}),
        )
    )
    assert registered == ["good"]
    assert registry.get("good") is not None


def test_builtin_github_connection_registers_three_tools(tmp_path):
    root = Path(__file__).resolve().parents[1]
    gateway = ConnectionGateway(tmp_path)
    record = ConnectionRecord(
        name="github",
        kind="mcp",
        url="stdio",
        transport="stdio",
        command=sys.executable,
        args=(str(root / "app" / "mcp_servers" / "github_mcp.py"),),
        cwd=str(root),
        enabled=True,
    )
    registry = ToolRegistry()

    async def scenario():
        bridge = MCPBridge(gateway)
        try:
            return await register_mcp_tools(
                registry, gateway, connections={"github": record}, bridge=bridge
            )
        finally:
            await bridge.close()

    names = asyncio.run(scenario())
    assert set(names) == {"github_search_repos", "github_list_repo_tools", "github_pull_plugin"}
    assert _tool(registry, "github_pull_plugin").is_dangerous() is True
    assert _tool(registry, "github_search_repos").is_dangerous() is False
    assert _tool(registry, "github_search_repos").spec()["parameters"]["required"] == ["q"]


def test_duplicate_remote_names_are_qualified():
    registry = ToolRegistry()
    bridge = FakeBridge({"a": [_remote("same")], "b": [_remote("same")]})
    names = asyncio.run(
        register_mcp_tools(
            registry,
            None,
            connections={"a": _record("a"), "b": _record("b")},
            bridge=bridge,
        )
    )
    assert names == ["mcp_a_same", "mcp_b_same"]
    assert len(set(names)) == 2