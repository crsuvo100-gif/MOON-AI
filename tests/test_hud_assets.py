"""HUD asset smoke tests.

These cover the static shell and theme payload, not the bearer gate, so they
run in local-only mode: otherwise a developer's ``MOON_TERMINAL_TOKEN`` in
``.env`` would 401 them and hide real asset failures.
"""
import pytest
from fastapi.testclient import TestClient

import app.terminal_interface as terminal_interface
from app.terminal_interface import app


@pytest.fixture(autouse=True)
def _local_only(monkeypatch):
    monkeypatch.setattr(terminal_interface, "TERMINAL_TOKEN", "", raising=False)
    yield


def test_hud_is_served():
    response = TestClient(app).get("/ui")

    assert response.status_code == 200
    assert "MOON-AI — NEURAL CORE" in response.text
    assert "fetch('/theme.json')" in response.text


def test_hud_theme_is_served_as_json():
    response = TestClient(app).get("/theme.json")

    assert response.status_code == 200
    assert response.json()["theme"] == "mono-red-black"
