"""RC-06: every /api/* failure returns the canonical {"error": ...} envelope.

The API used to mix FastAPI's default {"detail": ...} (401/404/422) with
{"error": ...} from the route handlers.  These tests pin the contract without
importing the full terminal app (heavy): the routers are mounted on a tiny app
that shares the same handlers and the same auth predicate.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.api import errors
from app.api.gateway import get_gateway_router
from app.api.interface import get_interface_router


class Body(BaseModel):
    count: int


def _build() -> FastAPI:
    app = FastAPI()
    errors.install_error_handlers(app)
    app.include_router(get_interface_router(), prefix="/api/interface")
    app.include_router(get_gateway_router(), prefix="/api/gateway")
    return app


@pytest.fixture()
def deny(monkeypatch):
    """Auth closed: every /api/* request is unauthenticated."""
    monkeypatch.setattr("app.api.interface._auth_ok", lambda headers: False)
    monkeypatch.setattr("app.terminal_interface.TERMINAL_TOKEN", "test-token")
    monkeypatch.setattr("app.terminal_interface._token_ok", lambda headers: False)
    return TestClient(_build())


@pytest.fixture()
def allow(monkeypatch):
    """Auth open: the same routes, so 404/422 paths are reachable."""
    monkeypatch.setattr("app.api.interface._auth_ok", lambda headers: True)
    monkeypatch.setattr("app.terminal_interface.TERMINAL_TOKEN", "")
    return TestClient(_build())


def test_unauthorized_uses_error_envelope(deny):
    r = deny.get("/api/interface/capabilities")
    assert r.status_code == 401
    assert r.json() == {"error": "Unauthorized", "status": 401}
    assert "detail" not in r.json()


def test_gateway_unauthorized_uses_error_envelope(deny):
    r = deny.get("/api/gateway/gateway/health")
    assert r.status_code == 401
    assert r.json()["error"] == "Unauthorized"
    assert "detail" not in r.json()


def test_gateway_requires_configured_token(monkeypatch):
    """A configured token must gate /api/gateway/*, not accept every request."""
    monkeypatch.setattr("app.api.interface._auth_ok", lambda headers: False)
    monkeypatch.setattr("app.terminal_interface.TERMINAL_TOKEN", "SECRET")
    monkeypatch.setattr(
        "app.terminal_interface._token_ok",
        lambda headers: headers.get("authorization") == "Bearer SECRET",
    )
    client = TestClient(_build())
    assert client.get("/api/gateway/gateway/health").status_code == 401
    assert client.get(
        "/api/gateway/gateway/health",
        headers={"authorization": "Bearer SECRET"},
    ).status_code == 200


def test_not_found_uses_error_envelope(allow):
    r = allow.get("/api/interface/does-not-exist")
    assert r.status_code == 404
    payload = r.json()
    assert "error" in payload and "status" in payload
    assert "detail" not in payload


def test_validation_error_uses_error_envelope():
    app = FastAPI()
    errors.install_error_handlers(app)

    @app.post("/echo")
    def echo(body: Body) -> dict:
        return {"count": body.count}

    with TestClient(app) as client:
        r = client.post("/echo", json={"count": "not-an-int"})
        assert r.status_code == 422
        payload = r.json()
        assert "error" in payload and "status" in payload
        assert "count" in payload["error"]
        assert "detail" not in payload


def test_success_still_returns_its_own_shape(allow):
    r = allow.get("/api/interface/version")
    assert r.status_code == 200
    assert "error" not in r.json()