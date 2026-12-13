"""Secret and sensitive-data redaction.

Memory, logs, traces, and error messages all pass through this module before
leaving the process.  The patterns are deliberately conservative: they target
known credential formats and key/value assignment, while ordinary prose is left
alone.

Logging support
---------------
:func:`install_logging_redaction` attaches a :class:`RedactingFilter` to the
handlers that actually emit records (root and, by default, every existing
logger).  Handler-level filters are used on purpose: logger-level filters do
not apply to records logged by child loggers, while handler filters do, so
third-party loggers and the MCP server are covered as well.  Exception text is
formatted and redacted here and cached on ``record.exc_text``, which the
handler's formatter then reuses -- so a handler with its own formatter still
gets clean output.
"""

from __future__ import annotations

import logging
import re
import traceback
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
        re.search(pattern, value, re.IGNORECASE) is not None for pattern, _ in _SECRET_PATTERNS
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


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------


def _render_exception(exc_info: Any) -> str:
    if not exc_info or exc_info[0] is None:
        return ""
    exc_type, exc, tb = exc_info
    if not (isinstance(exc_type, type) and issubclass(exc_type, BaseException)):
        return ""
    return "".join(traceback.format_exception(exc_type, exc, tb))


def _redact_uvicorn_access(record: logging.LogRecord) -> bool:
    """Redact a uvicorn access record without breaking its access formatter.

    uvicorn's access formatter unpacks ``record.args`` into exactly five
    fields.  The generic path below pre-renders ``msg`` and sets ``args`` to
    None, which makes that formatter raise and drops the log line, so the
    structured tuple is kept and only the request path is redacted in place.
    """
    if record.name != "uvicorn.access":
        return False
    args = record.args
    if not isinstance(args, tuple) or len(args) != 5:
        # Not the structured shape uvicorn's formatter expects: leaving the
        # record untouched is better than crashing the formatter.
        return True
    client_addr, method, full_path, http_version, status_code = args
    if not isinstance(full_path, str):
        return True
    record.args = (
        client_addr,
        method,
        redact_text(full_path),
        http_version,
        status_code,
    )
    return True


def redact_record(record: logging.LogRecord) -> None:
    """Redact *record* in place.  Safe to call on records with odd args.

    Never raises: logging must stay up even if a caller passes arguments that
    do not match the message template.
    """
    if _redact_uvicorn_access(record):
        return
    try:
        message = record.getMessage()
    except Exception:  # noqa: BLE001 - fall back to a redacted rendering
        message = f"{record.msg!r} {record.args!r}" if record.args else str(record.msg)
        record.msg = redact_text(message)
        record.args = None
        return
    record.msg = redact_text(message)
    record.args = None
    if record.exc_info and not record.exc_text:
        try:
            record.exc_text = redact_text(_render_exception(record.exc_info))
        except Exception:  # noqa: BLE001
            pass
    if record.stack_info:
        record.stack_info = redact_text(record.stack_info)


class RedactingFilter(logging.Filter):
    """Handler filter that redacts a record before any handler sees it."""

    def filter(self, record: logging.LogRecord) -> bool:
        redact_record(record)
        return True


class RedactingFormatter(logging.Formatter):
    """Formatter that redacts the final rendered line.

    Useful for handlers that are created before :func:`install_logging_redaction`
    runs, or for code that formats records itself.
    """

    def format(self, record: logging.LogRecord) -> str:
        return redact_text(super().format(record))


def _candidate_loggers(
    logger: logging.Logger, *, include_existing_loggers: bool
) -> list[logging.Logger]:
    loggers = [logger]
    if include_existing_loggers:
        loggers.extend(
            item
            for item in logging.Logger.manager.loggerDict.values()
            if isinstance(item, logging.Logger)
        )
    # De-duplicate by identity: loggerDict can contain the same object more
    # than once through placeholders/aliases in exotic setups.
    seen: set[int] = set()
    unique: list[logging.Logger] = []
    for item in loggers:
        if id(item) not in seen:
            seen.add(id(item))
            unique.append(item)
    return unique


def install_logging_redaction(
    logger: logging.Logger | None = None, *, include_existing_loggers: bool = True
) -> int:
    """Redact everything emitted through the handlers under *logger*.

    Call this once at process start (after the logging configuration is
    applied).  Handler-level filters are used because logger-level filters do
    not reach child loggers, while handlers do -- so third-party libraries and
    the MCP server that log through propagated records are covered too.

    Idempotent: a handler that already carries a :class:`RedactingFilter` is
    left alone, so calling this twice does not stack filters.

    Returns the number of handlers newly covered.
    """
    target = logger if logger is not None else logging.getLogger()
    installed = 0
    for log in _candidate_loggers(target, include_existing_loggers=include_existing_loggers):
        for handler in log.handlers:
            if any(isinstance(f, RedactingFilter) for f in handler.filters):
                continue
            handler.addFilter(RedactingFilter())
            installed += 1
    return installed
