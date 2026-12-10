"""Centralised logging configuration for MOON-AI.

The root handler uses a redacting formatter and filter, so credentials that
land in log records (messages, tracebacks, structured payloads) never reach
stderr. `install_logging_redaction()` also covers handlers created before this
module runs, which is why it is called here as well as from the CLI entrypoint.
"""

from __future__ import annotations

import logging
import sys

from app.advanced_platform.redaction import (
    RedactingFilter,
    RedactingFormatter,
    install_logging_redaction,
)

_CONFIGURED = False

_LOG_FORMAT = "%(asctime)s | %(levelname)-5s | %(name)s | %(message)s"


def get_logger(name: str) -> logging.Logger:
    """Return a module logger with MOON-AI's standard formatting.

    If something else (uvicorn, an embedding app) configured root logging
    first, we still make sure the records that reach root are redacted.
    """
    logger = logging.getLogger(name)
    if not logging.getLogger().handlers or not _root_redacted():
        _configure_root()
    return logger


def _root_redacted() -> bool:
    return any(
        isinstance(f, RedactingFilter)
        for handler in logging.getLogger().handlers
        for f in handler.filters
    )


def _configure_root() -> None:
    """Attach MOON-AI's redacting root handler (if needed) and filter everything."""
    root = logging.getLogger()
    if not root.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(RedactingFormatter(_LOG_FORMAT))
        handler.addFilter(RedactingFilter())
        root.addHandler(handler)
        root.setLevel(logging.INFO)
    # Cover handlers that existed before us and re-assert idempotently.
    install_logging_redaction()
