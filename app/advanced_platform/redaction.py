"""Secret and sensitive-data redaction.

Memory, logs, traces, and error messages all pass through this module before
leaving the process.  The patterns are deliberately conservative: they target
known credential formats and key/value assignment, while ordinary prose is left
alone.
"""

from __future__ import annotations

import re
from typing import Any

# Order matters: longer/private-key shapes first.
_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"(?i)\b(api[_-]?key|apikey|secret|password|passwd|token|access[_-]?token|"
            r"refresh[_-]?token|auth[_-]?token|bearer)\b(\s*[:=]\s*)([^\s,;\"']+)"
        ),
        r"\1\2***",
    ),
    (
        re.compile(r"(?i)\b(bearer|basic)\s+([A-Za-z0-9._~+/=-]{8,})"),
        r"\1 ***",
    ),
    (
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "***AWS_KEY***",
    ),
    (
        re.compile(r"\bASIA[0-9A-Z]{16}\b"),
        "***AWS_KEY***",
    ),
    (
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
        "***GITHUB_TOKEN***",
    ),
    (
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
        "***SLACK_TOKEN***",
    ),
    (
        re.compile(r"\b(sk|pk|rk)-[A-Za-z0-9_-]{20,}\b"),
        "***API_KEY***",
    ),
    (
        re.compile(
            r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"
            r".*?"
            r"-----END (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----",
            re.DOTALL,
        ),
        "***PRIVATE_KEY***",
    ),
    (
        re.compile(r"(?i)\b(password|passwd|pwd)\b(\s*[:=]\s*)([^\s,;]+)"),
        r"\1\2***",
    ),
    (
        re.compile(r"(?i)([?&](?:token|key|secret|sig|signature|password)=)([^\s&]+)"),
        r"\1***",
    ),
)

_SENSITIVE_KEYS = {
    "authorization",
    "api_key",
    "apikey",
    "access_token",
    "refresh_token",
    "token",
    "secret",
    "password",
    "passwd",
    "client_secret",
    "private_key",
    "private_key_id",
}


def redact_text(text: str | None) -> str:
    """Return *text* with credential-shaped values replaced by placeholders."""
    if not text:
        return ""
    value = str(text)
    for pattern, replacement in _SECRET_PATTERNS:
        value = pattern.sub(replacement, value)
    return value


def is_secret(value: str) -> bool:
    """Cheap heuristic used before writing a value into memory."""
    if not value or len(value) < 6:
        return False
    return any(
        re.search(pattern, value, re.IGNORECASE) is not None
        for pattern, _ in _SECRET_PATTERNS
    ) or bool(
        re.search(
            r"(?i)(password|passwd|secret|token|api[_-]?key)\s*[:=]",
            value,
        )
    )


def redact_mapping(data: Any, _key: str | None = None) -> Any:
    """Recursively redact sensitive keys and secret-looking string values."""
    if isinstance(data, dict):
        out: dict[str, Any] = {}
        for key, value in data.items():
            if _key is not None and str(key).lower() in _SENSITIVE_KEYS:
                out[key] = "***"
            else:
                out[key] = redact_mapping(value, _key=str(key))
        return out
    if isinstance(data, list):
        return [redact_mapping(item, _key=_key) for item in data]
    if isinstance(data, str):
        if _key is not None and _key.lower() in _SENSITIVE_KEYS:
            return "***"
        return redact_text(data)
    return data