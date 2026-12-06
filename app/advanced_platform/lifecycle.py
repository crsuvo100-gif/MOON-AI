"""Lifecycle management: eager/lazy servers, atomic reload, clean shutdown."""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path
from typing import Any, Mapping

from .observability import Tracer
from .policy import ApprovalManager, BudgetGovernor, ToolPolicy
from .registry import MCPServerConfig, ToolRegistry


_ENV_REF = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)")


def _expand(value: str, env: Mapping[str, str]) -> str:
    def repl(match: re.Match[str]) -> str:
        key = match.group(1) or match.group(2) or ""
        if key in env:
            return str(env[key])
        return match.group(0)

    return _ENV_REF.sub(repl, value)


def normalize_connections(connections: Mapping[str, MCPServerConfig] | list[MCPServerConfig]) -> dict[str, MCPServerConfig]:
    if isinstance(connections, Mapping):
        return {str(name): config for name, config in connections.items()}
    return {server.name: server for server in connections}


def load_connections(path: str | Path, *, environ: Mapping[str, str] | None = None) -> dict[str, MCPServerConfig]:
    """Load a small JSON config file.

    Example::

        {"servers": [
          {"name": "github", "command": "python", "args": ["-m", "app.mcp_servers.github_mcp"],
           "eager": true, "env": {"GITHUB_TOKEN": "${GITHUB_TOKEN}"}}
        ]}

    ``${ENV}`` placeholders are expanded at load time.  Values are returned in
    the config object; callers should avoid logging them.
    """
    env = dict(os.environ if environ is None else environ)
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    entries = raw.get("servers") if isinstance(raw, dict) else raw
    if not isinstance(entries, list):
        raise ValueError("config must be a list or contain a 'servers' list")
    out: dict[str, MCPServerConfig] = {}
    for entry in entries:
        name = str(entry.get("name") or "").strip()
        if not name:
            raise ValueError("server entry is missing 'name'")
        if name in out:
            raise ValueError(f"duplicate server name {name!r}")
        config = MCPServerConfig(
            name=name,
            enabled=bool(entry.get("enabled", True)),
            eager=bool(entry.get("eager", True)),
            transport=str(entry.get("transport", "stdio")),
            command=entry.get("command"),
            args=tuple(str(arg) for arg in entry.get("args", [])),
            env={
                str(key): _expand(str(value), env)
                for key, value in (entry.get("env") or {}).items()
            },
            url=entry.get("url"),
            timeout_s=float(entry.get("timeout_s", 30.0)),
            rate_per_second=entry.get("rate_per_second"),
            description=str(entry.get("description", "")),
        )
        out[name] = config
    return out


class ToolLifecycle:
    """Owns the registry and its connection set with explicit reload semantics."""

    def __init__(
        self,
        *,
        registry: ToolRegistry,
        policy: ToolPolicy | None = None,
        budget: BudgetGovernor | None = None,
        approvals: ApprovalManager | None = None,
        tracer: Tracer | None = None,
        max_retries: int = 1,
        close_bridge_on_shutdown: bool = True,
    ) -> None:
        self.registry = registry
        self.connections: dict[str, MCPServerConfig] = {}
        self._closed = False
        self.close_bridge_on_shutdown = close_bridge_on_shutdown

    async def start(
        self,
        connections: Mapping[str, MCPServerConfig] | list[MCPServerConfig] | str | Path,
        *,
        eager: bool = True,
        config_path: str | Path | None = None,
    ) -> dict[str, Any]:
        if self._closed:
            raise RuntimeError("lifecycle is closed")
        if config_path is not None:
            connections = load_connections(config_path)
        elif isinstance(connections, (str, Path)):
            connections = load_connections(connections)
        self.connections = normalize_connections(connections)
        result = await self.registry.discover(self.connections, eager=eager)
        result["connections"] = list(self.connections)
        return result

    async def reload(
        self,
        connections: Mapping[str, MCPServerConfig] | list[MCPServerConfig] | str | Path,
        *,
        eager: bool = True,
        config_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Discover the new set, then swap it in only if discovery is clean."""
        if self._closed:
            raise RuntimeError("lifecycle is closed")
        if config_path is not None:
            connections = load_connections(config_path)
        elif isinstance(connections, (str, Path)):
            connections = load_connections(connections)
        new_connections = normalize_connections(connections)
        specs, errors = await self.registry.collect(new_connections, eager=eager)
        if errors and eager:
            # A failed eager server means the public tool surface is unknown;
            # refuse to swap and keep the old working registry intact.
            return {
                "swapped": False,
                "errors": errors,
                "tools": self.registry.tool_names,
            }
        self.registry.replace_all(specs, lazy=not eager)
        self.connections = new_connections
        return {
            "swapped": True,
            "errors": errors,
            "registered": 0 if eager else len(specs),
            "lazy": len(specs) if not eager else 0,
            "tools": self.registry.tool_names,
        }

    async def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self.close_bridge_on_shutdown:
            try:
                await self.registry.close()
            except Exception:  # noqa: BLE001 - shutdown must not raise
                pass
        # Locks are per-server and are released with the event loop's tasks;
        # there are no background timers to cancel in this implementation.