"""Regression tests for the local_llm_query tool (HTTP error vs connection error)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from agent.engine import _tool_local_llm_query


class _ErrorHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        body = json.dumps({"error": "boom"}).encode()
        self.send_response(500)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):  # keep test output clean
        pass


@pytest.fixture(scope="module")
def error_server():
    server = HTTPServer(("127.0.0.1", 0), _ErrorHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()


@pytest.mark.asyncio
async def test_http_error_reports_status_not_connection_failure(error_server):
    """HTTPError subclasses URLError; the status branch must win (regression)."""
    result = await _tool_local_llm_query({"prompt": "hi", "base_url": error_server})
    assert "error" in result
    assert "HTTP 500" in result["error"]
    assert "Cannot reach Ollama" not in result["error"]


@pytest.mark.asyncio
async def test_connection_refused_reports_unreachable():
    result = await _tool_local_llm_query({"prompt": "hi", "base_url": "http://127.0.0.1:1"})
    assert "Cannot reach Ollama" in result["error"]
    assert "HTTP " not in result["error"]