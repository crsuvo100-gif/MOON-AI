"""Expose tools from MOON-AI's MCP connections as first-class agent tools.

A :class:`app.tools.base.BaseTool` is the unit the agent loop already knows how
to describe and dispatch, so an MCP server does not need its own integration:
each remote tool is wrapped in an :class:`MCPTool` and registered in the normal
:class:`app.tools.registry.ToolRegistry`. The model then sees and calls it like
any other function.

The built-in GitHub server (``app/mcp_servers/github_mcp.py``) is bootstrapped in-memory
when no ``github`` MCP connection exists. It is a local subprocess, not a
Marketplace app: nothing is installed into a GitHub account, and no external
credential is used beyond ``GITHUB_TOKEN`` (optional, already in the process
environment).

Connections are opened lazily and cached for the process lifetime. A dead
server fails its next call and is reconnected automatically; it can never take
MOON-AI down at startup.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Protocol, Callable

from app.tools.base import BaseTool

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
GITHUB_MCP_SERVER = REPO_ROOT / "app" / "mcp_servers" / "github_mcp.py"


def _repo_origin() -> str:
    """Best-effort origin URL for this checkout (empty when there is none)."""
    try:
        result = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception:  # noqa: BLE001
        return ""
    url = (result.stdout or "").strip()
    return url if result.returncode == 0 and url else ""


def _content_text(data: Any) -> str:
    """Turn an MCP ``tools/call`` result into text for the model."""
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        content = data.get("content")
        if isinstance(content, list):
            parts = [
                str(block["text"])
                for block in content
                if isinstance(block, dict) and isinstance(block.get("text"), str)
            ]
            if parts:
                return "\n".join(parts)
        if "result" in data:
            return _content_text(data["result"])
    try:
        return json.dumps(data, ensure_ascii=False, default=str)
    except Exception:  # noqa: BLE001
        return repr(data)


class MCPTool(BaseTool):
    """A tool exposed by an MCP connection, wrapped as a MOON tool."""

    def __init__(
        self,
        *,
        connection: str,
        tool: str,
        name: str,
        description: str,
        input_schema: dict[str, Any],
        call: Callable[[dict[str, Any]], Awaitable[Any]],
        dangerous: bool = False,
    ) -> None:
        self.name = name
        self.description = description or f"Run MCP tool {tool!r} on connection {connection!r}."
        self._connection = connection
        self._tool = tool
        self._call = call
        self._input_schema = input_schema or {"type": "object", "properties": {}}
        self._dangerous = dangerous

    def spec(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self._input_schema,
        }

    def is_dangerous(self) -> bool:
        return self._dangerous

    async def execute(self, **kwargs: Any) -> str:
        try:
            data = await self._call(dict(kwargs))
        except Exception as exc:  # noqa: BLE001
            return f"[mcp:{self._tool}] error: {exc}"
        return _content_text(data)


@dataclass
class _Session:
    record: Any
    connector: Any
    tools: list[dict[str, Any]] = field(default_factory=list)


class MCPBridge:
    """Lazy, cached bridge from MCP connections to :class:`MCPTool` wrappers."""

    def __init__(self, gateway: Any) -> None:
        self._gateway = gateway
        self._sessions: dict[str, _Session] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def _lock(self, connection: str) -> asyncio.Lock:
        if connection not in self._locks:
            self._locks[connection] = asyncio.Lock()
        return self._locks[connection]

    def _record(self, connections: dict[str, Any], name: str) -> Any:
        record = connections.get(name)
        if record is None:
            raise LookupError(f"no MCP connection named {name!r}")
        return record

    async def _session_locked(
        self,
        connections: dict[str, Any],
        name: str,
        *,
        load_tools: bool,
    ) -> _Session:
        """Open a session. Caller must hold :meth:`_lock` for ``name``."""
        session = self._sessions.get(name)
        if session is not None:
            if load_tools and not session.tools:
                await self._fetch_tools(session)
            return session

        record = self._record(connections, name)
        connector = self._gateway.build_connector(record)
        connected = await connector.connect()
        if not connected.ok:
            await connector.close()
            raise RuntimeError(connected.error or "MCP connect failed")

        session = _Session(record=record, connector=connector)
        self._sessions[name] = session
        if load_tools:
            await self._fetch_tools(session)
        return session

    async def _session(
        self,
        connections: dict[str, Any],
        name: str,
        *,
        load_tools: bool,
    ) -> _Session:
        async with self._lock(name):
            return await self._session_locked(connections, name, load_tools=load_tools)

    async def _fetch_tools(self, session: _Session) -> None:
        result = await session.connector.list_tools()
        if not result.ok:
            raise RuntimeError(result.error or "MCP tools/list failed")
        session.tools = list((result.data or {}).get("tools", []))

    async def list_tools(self, connections: dict[str, Any], name: str) -> list[dict[str, Any]]:
        session = await self._session(connections, name, load_tools=True)
        return list(session.tools)

    async def call_tool(
        self,
        connections: dict[str, Any],
        name: str,
        tool: str,
        arguments: dict[str, Any],
    ) -> Any:
        async with self._lock(name):
            session = self._sessions.get(name)
            if session is None:
                session = await self._session_locked(connections, name, load_tools=False)
            try:
                result = await session.connector.call_tool(tool, arguments)
            except Exception:
                # Transport errors surface as exceptions from some connectors;
                # reconnect and retry once before giving up.
                await session.connector.close()
                self._sessions.pop(name, None)
                session = await self._session_locked(connections, name, load_tools=False)
                result = await session.connector.call_tool(tool, arguments)
            if not result.ok:
                # One reconnect-and-retry: a server that died between calls is
                # the common failure, and rebuilding the session is cheap.
                await session.connector.close()
                self._sessions.pop(name, None)
                session = await self._session_locked(connections, name, load_tools=False)
                result = await session.connector.call_tool(tool, arguments)
            if not result.ok:
                raise RuntimeError(result.error or f"MCP call failed for {tool!r}")
            return result.data

    async def close(self) -> None:
        for session in self._sessions.values():
            try:
                await session.connector.close()
            except Exception:  # noqa: BLE001
                logger.debug("MCP session close failed", exc_info=True)
        self._sessions.clear()


def _connections_for(gateway: Any) -> dict[str, Any]:
    """All enabled MCP connections, plus the built-in GitHub server if needed."""
    from app.connector.gateway import ConnectionRecord

    connections: dict[str, Any] = {}
    for record in gateway.list():
        if record.kind == "mcp":
            connections[record.name] = record

    if "github" not in connections and GITHUB_MCP_SERVER.exists():
        origin = _repo_origin()
        env: dict[str, str] | None = None
        if origin:
            # MCPConnector passes env to the child verbatim; merge so the
            # subprocess still has PATH and the rest of MOON-AI's environment.
            env = {**os.environ, "MOON_MCP_REPO_URL": origin}
        connections["github"] = ConnectionRecord(
            name="github",
            kind="mcp",
            url="stdio",
            transport="stdio",
            command=sys.executable,
            args=(str(GITHUB_MCP_SERVER),),
            cwd=str(REPO_ROOT),
            env=env,
            scope="mcp.read",
            enabled=True,
        )
    return connections


class ToolBridge(Protocol):
    """Minimal MCP client surface used by the registration helper."""

    async def list_tools(self, connections: dict[str, Any], name: str) -> list[dict[str, Any]]:
        ...

    async def call_tool(
        self,
        connections: dict[str, Any],
        name: str,
        tool: str,
        arguments: dict[str, Any],
    ) -> Any:
        ...


def _registry_contains(registry: Any, name: str) -> bool:
    """Best-effort collision check for registries that expose ``get``/``__contains__``."""
    getter = getattr(registry, "get", None)
    if callable(getter):
        try:
            return getter(name) is not None
        except Exception:  # noqa: BLE001
            return False
    try:
        return name in registry  # type: ignore[operator]
    except TypeError:
        return False


async def register_mcp_tools(
    registry: Any,
    gateway: Any,
    *,
    connections: dict[str, Any] | None = None,
    bridge: ToolBridge | None = None,
) -> list[str]:
    """Register every tool from every enabled MCP connection.

    Returns the list of tool names that were registered. Unreachable servers
    are skipped with a warning, not raised: MCP availability is optional and
    must not block brain setup.
    """
    bridge = bridge or MCPBridge(gateway)
    if connections is None:
        connections = _connections_for(gateway)

    # Load all tool lists first so names can be made unique across connections
    # without a second round trip.
    available: dict[str, list[dict[str, Any]]] = {}
    for name in sorted(connections):
        record = connections[name]
        if record.kind != "mcp" or not record.enabled:
            continue
        try:
            available[name] = await bridge.list_tools(connections, name)
        except Exception as exc:  # noqa: BLE001
            logger.warning("MCP connection %r unavailable; skipping its tools: %s", name, exc)
            continue

    remote_counts: Counter[str] = Counter()
    for tools in available.values():
        for remote in tools:
            remote_name = remote.get("name")
            if isinstance(remote_name, str) and remote_name:
                remote_counts[remote_name] += 1

    registered: list[str] = []
    for name, tools in available.items():
        for remote in tools:
            remote_name = remote.get("name")
            if not isinstance(remote_name, str) or not remote_name:
                continue
            if remote_counts[remote_name] == 1:
                tool_name = remote_name
            else:
                tool_name = f"mcp_{name}_{remote_name}"

            if _registry_contains(registry, tool_name):
                alternate = f"mcp_{name}_{tool_name}"
                if _registry_contains(registry, alternate):
                    logger.warning(
                        "Skipping MCP tool %r on connection %r: name collision",
                        tool_name,
                        name,
                    )
                    continue
                logger.warning(
                    "Renaming MCP tool %r on connection %r to %r to avoid collision",
                    tool_name,
                    name,
                    alternate,
                )
                tool_name = alternate

            def _call(
                args: dict[str, Any],
                _name: str = name,
                _remote: str = remote_name,
            ) -> Awaitable[Any]:
                return bridge.call_tool(connections, _name, _remote, args)

            registry.register(
                MCPTool(
                    connection=name,
                    tool=remote_name,
                    name=tool_name,
                    description=remote.get("description") or "",
                    input_schema=remote.get("inputSchema") or {},
                    call=_call,
                    dangerous=remote_name == "github_pull_plugin",
                )
            )
            registered.append(tool_name)

    return registered