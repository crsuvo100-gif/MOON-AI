"""Bearer-auth surface policy, kept dependency-free so it is unit-testable.

When TERMINAL_TOKEN is set, every route must carry a valid Bearer token
except the paths listed here. Static HUD assets (the page and its theme)
carry no secrets; every API endpoint — including CYCLONE's /cyclone/api/*
read/exec primitives — stays token-gated.
"""

PUBLIC_PATHS = {"/api/health", "/health", "/openapi.json", "/docs", "/redoc", "/favicon.ico"}

HUD_PUBLIC_PATHS = {"/hud", "/hud/", "/hud.html", "/theme.json"}


def is_public(path: str) -> bool:
    """True when a request path must skip bearer auth."""
    if path in PUBLIC_PATHS:
        return True
    if path in HUD_PUBLIC_PATHS:
        return True
    # /hud.<ext> serves the same static page/JS bundle.
    return path.startswith("/hud.")


# Backwards-compatible aliases used by app/terminal_interface.py.
_PUBLIC_PATHS = PUBLIC_PATHS
_IS_PUBLIC = is_public