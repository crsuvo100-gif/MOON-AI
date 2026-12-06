"""Stdio and HTTP MCP bridges.

The registry is transport-agnostic.  This module implements the two common
MCP transports so the platform can be exercised against a real stdio process
without a remote service.
"""

from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass, field
from typing import Any

from .errors import ErrorPhase, ToolError
from .registry import MCPServerConfig, ToolBridge


@dataclass
class StdioBridge(ToolBridge):
    """A real MCP stdio client with newline or Content-Length framing.

    ``framing="newline"`` is the common test-server format (one JSON object per
    line).  ``framing="content-length"`` implements the MCP stdio header spec.
    """

    command: str
    args: tuple[str, ...] = ()
    env: dict[str, str] = field(default_factory=dict)
    cwd: str | None = None
    timeout_s: float = 30.0
    framing: str = "newline"
    _proc: asyncio.subprocess.Process | None = field(default=None, init=False, repr=False)
    _stderr: asyncio.StreamReader | None = field(default=None, init=False, repr=False)
    _stderr_task: asyncio.Task[None] | None = field(default=None, init=False, repr=False)
    _next_id: int = field(default=1, init=False, repr=False)

    @classmethod
    def from_config(cls, config: MCPServerConfig) -> "StdioBridge":
        if not config.command:
            raise ToolError(
                config.name, "", ErrorPhase.CONNECT, "server has no command", retryable=False
            )
        return cls(
            command=config.command,
            args=tuple(config.args or ()),
            env=dict(config.env or {}),
            timeout_s=config.timeout_s,
        )

    @property
    def name(self) -> str:
        return self.command

    async def start(self) -> None:
        if self._proc is not None and self._proc.returncode is None:
            return
        env = os.environ.copy()
        env.update({str(k): str(v) for k, v in self.env.items() if v is not None})
        self._proc = await asyncio.create_subprocess_exec(
            self.command,
            *self.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            cwd=self.cwd,
        )
        assert self._proc.stderr is not None
        self._stderr = self._proc.stderr
        self._stderr_task = asyncio.create_task(self._drain_stderr())

    async def _drain_stderr(self) -> None:
        assert self._stderr is not None
        try:
            while True:
                line = await self._stderr.readline()
                if not line:
                    break
                # Keep stderr bounded and available for diagnostics.  Do not
                # send it back into the tool result.
                if len(getattr(self, "_stderr_text", "")) < 65536:
                    self._stderr_text = (
                        getattr(self, "_stderr_text", "") + line.decode("utf-8", "replace")
                    )[-65536:]
        except Exception:  # noqa: BLE001 - stderr reader is best-effort
            pass

    async def _ensure_started(self) -> None:
        if self._proc is None or self._proc.returncode is not None:
            await self.start()
            await self._request(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "moon-ai", "version": "1.0.0"},
                },
                timeout_s=self.timeout_s,
            )
            await self._send(
                {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
            )

    async def _send(self, payload: dict[str, Any]) -> None:
        assert self._proc and self._proc.stdin
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if self.framing == "content-length":
            self._proc.stdin.write(
                b"Content-Length: " + str(len(data)).encode() + b"\r\n\r\n" + data
            )
        else:
            self._proc.stdin.write(data + b"\n")
        await self._proc.stdin.drain()

    async def _read_message(self) -> dict[str, Any] | None:
        assert self._proc and self._proc.stdout
        if self.framing == "content-length":
            headers: dict[str, str] = {}
            while True:
                line = await self._proc.stdout.readline()
                if not line:
                    return None
                text = line.decode("ascii", "replace").strip()
                if not text:
                    break
                if ":" in text:
                    key, value = text.split(":", 1)
                    headers[key.strip().lower()] = value.strip()
            length = int(headers.get("content-length", "0"))
            if length <= 0:
                return None
            raw = await self._proc.stdout.readexactly(length)
        else:
            raw = await self._proc.stdout.readline()
            if not raw:
                return None
        return json.loads(raw.decode("utf-8"))

    async def _request(
        self, method: str, params: dict[str, Any], *, timeout_s: float | None = None
    ) -> dict[str, Any]:
        await self._ensure_started()
        request_id = self._next_id
        self._next_id += 1
        await self._send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        deadline = asyncio.get_running_loop().time() + (timeout_s or self.timeout_s)
        while True:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise ToolError(
                    self.name, method, ErrorPhase.CALL, "MCP request timed out", retryable=True
                )
            message = await asyncio.wait_for(self._read_message(), timeout=remaining)
            if message is None:
                raise ToolError(
                    self.name, method, ErrorPhase.CONNECT, "MCP process exited", retryable=False
                )
            if message.get("id") != request_id:
                # Notifications / unrelated responses are ignored.
                continue
            if "error" in message:
                error = message["error"] or {}
                message_text = str(error.get("message") or error)
                retryable = error.get("code") in {-32000, -32001, -32002}
                raise ToolError(
                    self.name, method, ErrorPhase.CALL, message_text, retryable=retryable
                )
            return message.get("result") or {}

    async def list_tools(self, server: str) -> list[dict[str, Any]]:
        result = await self._request("tools/list", {})
        tools = result.get("tools") or []
        return [dict(tool) for tool in tools if isinstance(tool, dict)]

    async def call_tool(
        self, server: str, tool: str, arguments: dict[str, Any], *, timeout_s: float
    ) -> Any:
        result = await self._request(
            "tools/call", {"name": tool, "arguments": arguments}, timeout_s=timeout_s
        )
        return result

    async def reset(self, server: str) -> None:
        await self.close(server)

    async def close(self, server: str | None = None) -> None:
        if self._stderr_task is not None:
            self._stderr_task.cancel()
            self._stderr_task = None
        if self._proc is not None and self._proc.returncode is None:
            stdin = self._proc.stdin
            if stdin is not None:
                try:
                    stdin.close()
                except Exception:  # noqa: BLE001
                    pass
            try:
                await asyncio.wait_for(self._proc.wait(), timeout=2.0)
            except (asyncio.TimeoutError, ProcessLookupError):
                self._proc.kill()
                await self._proc.wait()


@dataclass
class HTTPBridge(ToolBridge):
    """Minimal JSON-RPC-over-HTTP MCP client."""

    url: str
    timeout_s: float = 30.0
    headers: dict[str, str] = field(default_factory=dict)
    _next_id: int = 0

    async def _post(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        import urllib.error
        import urllib.request

        self._next_id += 1
        payload = json.dumps(
            {"jsonrpc": "2.0", "id": self._next_id, "method": method, "params": params}
        ).encode()
        request = urllib.request.Request(
            self.url,
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json", **self.headers},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                body = json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            raise ToolError(
                self.url, method, ErrorPhase.CALL, f"HTTP {exc.code}", retryable=False
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ToolError(
                self.url, method, ErrorPhase.CONNECT, "transport failure", retryable=True, cause=exc
            ) from exc
        if body.get("error"):
            error = body["error"] or {}
            raise ToolError(
                self.url,
                method,
                ErrorPhase.CALL,
                str(error.get("message") or error),
                retryable=False,
            )
        return body.get("result") or {}

    async def list_tools(self, server: str) -> list[dict[str, Any]]:
        result = await self._post("tools/list", {})
        return [dict(tool) for tool in (result.get("tools") or []) if isinstance(tool, dict)]

    async def call_tool(
        self, server: str, tool: str, arguments: dict[str, Any], *, timeout_s: float
    ) -> Any:
        return await self._post("tools/call", {"name": tool, "arguments": arguments})

    async def reset(self, server: str) -> None:
        return None

    async def close(self, server: str | None = None) -> None:
        return None


def build_bridge(config: MCPServerConfig) -> ToolBridge:
    if str(config.transport).lower() in {"http", "streamable-http", "https"}:
        if not config.url:
            raise ToolError(
                config.name, "", ErrorPhase.CONNECT, "HTTP server has no URL", retryable=False
            )
        return HTTPBridge(url=config.url)
    return StdioBridge.from_config(config)


__all__ = ["HTTPBridge", "StdioBridge", "build_bridge"]
