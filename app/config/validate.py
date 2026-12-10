"""validate.py -- fail fast on configuration that would hurt at runtime.

The agent previously discovered bad settings mid-request (a malformed URL in a
model call, a non-positive max_tokens, a log level that pydantic silently
ignored). Those are cheap to detect at boot, so collect them once and let the
caller refuse to start instead of failing inside a request.

Everything here is pure and returns a list of human-readable problems; an empty
list means "safe to start". Callers decide whether that is an error.
"""

from __future__ import annotations

from typing import Protocol

_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
_ENVIRONMENTS = {"development", "staging", "production"}
_MIN_PRODUCTION_TOKEN_LENGTH = 16


class _SettingsLike(Protocol):
    @property
    def environment(self) -> str: ...

    @property
    def log_level(self) -> str: ...

    @property
    def model_base_url(self) -> str: ...

    @property
    def model_max_tokens(self) -> int: ...

    @property
    def model_temperature(self) -> float: ...


def _is_http_url(value: str) -> bool:
    value = (value or "").strip()
    return value.startswith("http://") or value.startswith("https://")


def validate_startup_config(
    settings: _SettingsLike,
    terminal_token: str = "",
) -> list[str]:
    """Return a list of startup problems (empty when the config is usable)."""
    problems: list[str] = []

    environment = str(getattr(settings, "environment", "") or "").strip().lower()
    if environment not in _ENVIRONMENTS:
        problems.append(
            f"environment={environment!r} must be one of {sorted(_ENVIRONMENTS)}"
        )

    log_level = str(getattr(settings, "log_level", "") or "").strip().upper()
    if log_level not in _LOG_LEVELS:
        problems.append(
            f"log_level={log_level or ''!r} is not a valid level; "
            f"expected one of {sorted(_LOG_LEVELS)}"
        )

    base_url = str(getattr(settings, "model_base_url", "") or "").strip()
    if not base_url:
        problems.append("model_base_url is empty; set MOON_MODEL_BASE_URL to an "
                        "OpenAI-compatible endpoint")
    elif not _is_http_url(base_url):
        problems.append(f"model_base_url={base_url!r} must start with http:// or https://")

    max_tokens = getattr(settings, "model_max_tokens", 0)
    try:
        max_tokens = int(max_tokens)
    except (TypeError, ValueError):
        problems.append(f"model_max_tokens={max_tokens!r} must be an integer")
        max_tokens = 0
    if max_tokens <= 0:
        problems.append(f"model_max_tokens={max_tokens} must be greater than 0")

    temperature = getattr(settings, "model_temperature", 0.0)
    try:
        temperature = float(temperature)
    except (TypeError, ValueError):
        problems.append(f"model_temperature={temperature!r} must be a number")
        temperature = 0.0
    if not 0.0 <= temperature <= 2.0:
        problems.append(
            f"model_temperature={temperature} is outside the valid range [0, 2]"
        )

    if environment == "production":
        token = (terminal_token or "").strip()
        if not token:
            problems.append(
                "MOON_TERMINAL_TOKEN is not set: the API would answer every "
                "request with no authentication. Set it (or run with "
                "MOON_ENV=development for local-only access)."
            )
        elif len(token) < _MIN_PRODUCTION_TOKEN_LENGTH:
            problems.append(
                f"MOON_TERMINAL_TOKEN is only {len(token)} characters; use at "
                f"least {_MIN_PRODUCTION_TOKEN_LENGTH} (openssl rand -hex 32)"
            )

    return problems