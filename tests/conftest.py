"""Pytest configuration for MOON-AI.

# Added top‑level fixtures for temporary repo copy and session guard.

Provides a `live` marker + session guard: tests that require a running model
backend (Ollama / live Orchestrator) are automatically SKIPPED when the backend
is unreachable, so CI on GitHub (no Ollama, no GPU) stays green and honest --
the skip reason clearly states WHY, and the offline-safe suite still runs.

Local dev with Ollama up: every test (including live ones) runs normally.
Force a dry run of the offline path with:  OLLAMA_HOST=127.0.0.1:9 pytest
"""

from __future__ import annotations

import os
import sys
import urllib.request

import pytest


def _ollama_reachable() -> bool:
    host = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434")
    # Allow forcing offline for CI / dry-runs. Note: shell variables cannot
    # contain hyphens, so the canonical name uses an underscore: MOON_AI_OFFLINE.
    # Legacy hyphenated name is still accepted for backwards compatibility.
    offline_val = os.environ.get("MOON-AI_OFFLINE", os.environ.get("MOON_AI_OFFLINE", ""))
    if offline_val in ("1", "true", "yes"):
        return False
    url = f"http://{host}/api/tags"
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


# Register the marker so pytest doesn't warn about it.
def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "live: test requires a live model backend (Ollama); auto-skipped when unreachable.",
    )
    # Ensure the venv site-packages resolves BEFORE every distro path. The
    # distro python3-playwright in /usr/lib/python3/dist-packages ships a stub
    # without the Node driver and must not shadow the venv playwright package.
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    if root not in sys.path:
        sys.path.insert(0, root)

    venv_site = os.path.abspath(
        os.path.join(sys.prefix, "lib", f"python{sys.version_info.major}.{sys.version_info.minor}", "site-packages")
    )
    if venv_site not in sys.path:
        sys.path.insert(0, venv_site)

    for _dir in (
        os.path.expanduser("~/.local/lib/python3.14/site-packages"),
        "/usr/lib/python3/dist-packages",
        "/usr/local/lib/python3.14/dist-packages",
        "/usr/lib/python3.14/dist-packages",
    ):
        if _dir not in sys.path and os.path.isdir(_dir):
            sys.path.append(_dir)


# === Test tiering (RC-01) =====================================================
# Every collected test is tagged with one tier marker at collection time, so the
# suite can be narrowed without moving files or stamping 1000+ tests:
#
#   unit        pure logic -- no DB, HTTP, process or model
#   integration real store/HTTP/process boundaries, no live model   <- default
#   slow        measured >5s (see `--durations=12`); opt in with `-m slow`
#   e2e         multi-component flow, often with a live model; opt in with `-m e2e`
#
# Default run is unit + integration. CI runs the fast tier and then the
# slow/e2e tier, so nothing is silently skipped in CI. Tiers were derived from
# the recorded `--durations=12` profile, not from guesswork: the >5s files and
# the four end-to-end flows are listed explicitly below.

_E2E_FILES = frozenset(
    {
        "tests/test_acceptance_flow.py",
        "tests/test_e2e_verification.py",
        "tests/test_live_llm_integration.py",
        "tests/test_self_evolution.py",
    }
)

_SLOW_FILES = frozenset(
    {
        "tests/test_computer_use.py",
        "tests/test_doctor_databases.py",
        "tests/test_global_connector.py",
        "tests/test_per_agent_brains.py",
        "tests/unit/test_v13_additive_extensions.py",
    }
)

_TIER_MARKERS = frozenset({"unit", "integration", "slow", "e2e"})
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _tier_for(rel_path: str) -> str:
    if rel_path in _E2E_FILES:
        return "e2e"
    if rel_path in _SLOW_FILES:
        return "slow"
    if rel_path.startswith("tests/unit/"):
        return "unit"
    return "integration"


def _apply_tier_markers(items: list) -> None:
    for item in items:
        path = getattr(item, "path", None)
        if path is None:
            continue
        rel = os.path.relpath(path, _REPO_ROOT).replace(os.sep, "/")
        # A file-level marker (written by hand) always wins over the mapping.
        if {m.name for m in item.iter_markers()} & _TIER_MARKERS:
            continue
        item.add_marker(getattr(pytest.mark, _tier_for(rel)))


# Session-wide reachability (computed once).
_OLLAMA_UP = _ollama_reachable()


def pytest_collection_modifyitems(config, items):
    _apply_tier_markers(items)
    if _OLLAMA_UP:
        return
    skip = pytest.mark.skip(
        reason="live model backend (Ollama) not reachable -> skipping live test "
               "(set OLLAMA_HOST / start Ollama to run; CI runs offline-safe suite)."
    )
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip)


# === Additional fixtures for temporary directories and sandboxed env ===
@pytest.fixture(scope="session")
def temp_dir(tmp_path_factory):
    """Provide a temporary directory for the entire test session.
    The directory is created once and cleaned up by pytest automatically.
    """
    return tmp_path_factory.mktemp("moon_temp")


@pytest.fixture(autouse=True)
def sandbox_env(monkeypatch, temp_dir):
    """Sandbox environment variables for each test.
    Prevents leakage of host env vars and ensures a clean PATH.
    """
    # Clear potentially dangerous vars.
    for var in ["PYTHONPATH", "PATH", "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"]:
        monkeypatch.delenv(var, raising=False)
    # Provide a minimal safe PATH.
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    # Ensure a temp directory for any file writes.
    monkeypatch.setenv("MOON-AI_TEMP", str(temp_dir))
    yield

