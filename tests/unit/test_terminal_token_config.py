"""Regression tests for the Terminal bearer-token configuration aliases (D-01).

The documented variable is MOON_TERMINAL_TOKEN.  Legacy deployments may still
set MOON-AI_TERMINAL_TOKEN or TERMINAL_ACCESS_TOKEN; all three must activate
the auth gate instead of silently leaving the API open.
"""

from __future__ import annotations

import pytest

from app.config.settings import Settings

_ALIASES = ("MOON_TERMINAL_TOKEN", "MOON-AI_TERMINAL_TOKEN", "TERMINAL_ACCESS_TOKEN")


@pytest.fixture(autouse=True)
def _clean_token_env(monkeypatch):
    for name in _ALIASES:
        monkeypatch.delenv(name, raising=False)
    yield


def _fresh_settings() -> Settings:
    # _env_file=None isolates the test from a developer's local .env values.
    return Settings(_env_file=None)


def test_documented_variable_enables_token(monkeypatch):
    monkeypatch.setenv("MOON_TERMINAL_TOKEN", "documented-token")
    assert _fresh_settings().terminal_access_token == "documented-token"


def test_legacy_dashed_variable_still_works(monkeypatch):
    monkeypatch.setenv("MOON-AI_TERMINAL_TOKEN", "legacy-token")
    assert _fresh_settings().terminal_access_token == "legacy-token"


def test_raw_field_name_still_works(monkeypatch):
    monkeypatch.setenv("TERMINAL_ACCESS_TOKEN", "raw-token")
    assert _fresh_settings().terminal_access_token == "raw-token"


def test_canonical_name_wins_when_several_are_set(monkeypatch):
    monkeypatch.setenv("MOON_TERMINAL_TOKEN", "canonical")
    monkeypatch.setenv("MOON-AI_TERMINAL_TOKEN", "legacy")
    assert _fresh_settings().terminal_access_token == "canonical"


def test_blank_token_means_local_only():
    assert _fresh_settings().terminal_access_token == ""


def test_terminal_interface_resolver_accepts_documented_variable(monkeypatch):
    from app.terminal_interface import _resolve_terminal_token

    monkeypatch.setenv("MOON_TERMINAL_TOKEN", "resolver-token")
    assert _resolve_terminal_token() == "resolver-token"


def test_terminal_interface_resolver_accepts_legacy_variable(monkeypatch):
    from app.terminal_interface import _resolve_terminal_token

    monkeypatch.setenv("MOON-AI_TERMINAL_TOKEN", "legacy-resolver")
    assert _resolve_terminal_token() == "legacy-resolver"
