"""Auth-surface policy tests: HUD assets are public, API/cyclone primitives are not."""
import pytest

from app.authz import PUBLIC_PATHS, is_public


@pytest.mark.parametrize("path", ["/hud", "/hud/", "/hud.html", "/theme.json", "/hud.js"])
def test_hud_assets_are_public(path):
    assert is_public(path) is True


@pytest.mark.parametrize(
    "path",
    [
        "/cyclone/api/read",
        "/cyclone/api/write",
        "/cyclone/api/ai",
        "/cyclone/api/search",
        "/cyclone/api/persistence",
        "/api/exec",
        "/api/cmd",
        "/api/moon-agent",
        "/api/agents/coding/run",
        "/api/tasks",
        "/api/logs",
        "/api/agents",
    ],
)
def test_sensitive_paths_are_not_public(path):
    assert is_public(path) is False


def test_health_and_docs_still_public():
    for path in PUBLIC_PATHS:
        assert is_public(path) is True


def test_hud_path_prefix_does_not_leak_api():
    # "/hud.foo" is a static asset name; "/hud/api/x" is not.
    assert is_public("/hud/api/x") is False