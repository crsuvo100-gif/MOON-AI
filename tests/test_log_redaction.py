"""RC-08: no secret may reach any log output, including third-party loggers.

The canaries are deliberately shaped like real credentials (OpenAI-style and
AWS-style) but are not live keys: they exist only to prove redaction runs
before a record reaches a handler.
"""

import io
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest

from app.advanced_platform.redaction import (
    RedactingFilter,
    RedactingFormatter,
    install_logging_redaction,
)

# sk-<24 chars> matches the API-key pattern; AKIA + 16 uppercase matches AWS.
CANARY = "sk-live-9f3Kq2mZ8xV1pL7wR4tY6bN0"
AWS_CANARY = "AKIA" + "ABCDEFGHIJKLMNOP"


@pytest.fixture()
def capture_logs():
    """Capture everything emitted to the root logger through one handler."""
    root = logging.getLogger()
    saved_handlers = root.handlers[:]
    saved_level = root.level
    for handler in saved_handlers:
        root.removeHandler(handler)
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(name)s:%(levelname)s:%(message)s"))
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    try:
        yield stream, handler
    finally:
        root.removeHandler(handler)
        handler.close()
        for saved in saved_handlers:
            root.addHandler(saved)
        root.setLevel(saved_level)


def test_third_party_logger_canary_never_reaches_output(capture_logs):
    stream, _ = capture_logs
    assert install_logging_redaction() >= 1

    # A logger that does not belong to this application (MCP server, SDK, ...).
    third_party = logging.getLogger("mcp.server.lowlevel.server")
    third_party.propagate = True
    third_party.info("connecting with token %s", CANARY)

    out = stream.getvalue()
    assert CANARY not in out, "third-party log output leaked a credential"
    assert "***" in out
    assert "mcp.server.lowlevel.server" in out


def test_exception_traceback_canary_is_redacted(capture_logs):
    stream, _ = capture_logs
    install_logging_redaction()

    logger = logging.getLogger("app.tests.exception")
    try:
        raise RuntimeError(f"upstream rejected token {CANARY}")
    except RuntimeError:
        logger.exception("request failed for %s", AWS_CANARY)

    out = stream.getvalue()
    assert CANARY not in out
    assert AWS_CANARY not in out
    assert "RuntimeError" in out, "traceback must still be readable"
    assert "request failed" in out


def test_install_is_idempotent(capture_logs):
    _, handler = capture_logs

    assert install_logging_redaction() >= 1
    assert install_logging_redaction() == 0
    assert sum(isinstance(f, RedactingFilter) for f in handler.filters) == 1


def test_ordinary_prose_is_preserved(capture_logs):
    stream, _ = capture_logs
    install_logging_redaction()

    logging.getLogger("app.tests.prose").info(
        "the token bucket is empty and the password policy changed"
    )

    out = stream.getvalue()
    assert "the token bucket is empty and the password policy changed" in out


def test_malformed_args_are_redacted_not_raised(capture_logs):
    stream, _ = capture_logs
    install_logging_redaction()

    # Two placeholders, two args, but the first is a credential: the fallback
    # must redact what it can instead of leaving the record unformatted.
    logging.getLogger("app.tests.badargs").warning(
        "value %s and %s", CANARY, "extra"
    )

    out = stream.getvalue()
    assert CANARY not in out
    assert "***" in out
    assert "--- Logging error ---" not in out


def test_handler_on_non_propagating_logger_is_covered(capture_logs):
    stream, _ = capture_logs
    logger = logging.getLogger("app.tests.local")
    logger.propagate = False
    local_handler = logging.StreamHandler(stream)
    local_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(local_handler)
    try:
        install_logging_redaction()
        logger.info("local api_key=%s", CANARY)
        assert CANARY not in stream.getvalue(), "own handler leaked a credential"
    finally:
        logger.removeHandler(local_handler)
        local_handler.close()
        logger.handlers.clear()
        logger.propagate = True


def test_install_on_parent_covers_child_loggers(capture_logs):
    stream, _ = capture_logs
    parent = logging.getLogger("app.tests.parent")
    parent.propagate = False
    parent_handler = logging.StreamHandler(stream)
    parent_handler.setFormatter(logging.Formatter("%(message)s"))
    parent.addHandler(parent_handler)
    try:
        install_logging_redaction(parent)
        logging.getLogger("app.tests.parent.child").info("token=%s", CANARY)
        assert CANARY not in stream.getvalue()
    finally:
        parent.removeHandler(parent_handler)
        parent_handler.close()
        parent.handlers.clear()


def test_redacting_formatter_alone(capture_logs):
    stream, _ = capture_logs
    root = logging.getLogger()
    # Only the redacting formatter handler is attached, so the assertion is
    # meaningful: no filter, formatter alone must protect the output.
    for existing in root.handlers[:]:
        root.removeHandler(existing)
    handler = logging.StreamHandler(stream)
    handler.setFormatter(RedactingFormatter("%(message)s"))
    root.addHandler(handler)
    try:
        logging.getLogger("app.tests.formatter").info("api_key=%s", CANARY)
        assert CANARY not in stream.getvalue()
    finally:
        root.removeHandler(handler)
        handler.close()


def test_structured_payload_is_redacted(capture_logs):
    stream, _ = capture_logs
    install_logging_redaction()

    payload = json.dumps({"headers": {"authorization": f"Bearer {CANARY}"}})
    logging.getLogger("app.tests.structured").info("request %s", payload)

    assert CANARY not in stream.getvalue()


def test_filter_returns_true_for_every_record(capture_logs):
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "plain %s", ("message",), None)
    assert RedactingFilter().filter(record) is True
    assert record.getMessage() == "plain message"

def test_app_logging_root_handler_redacts_end_to_end():
    """Fresh interpreter: the app's own root handler must not leak a canary."""
    repo_root = Path(__file__).resolve().parents[1]
    script = (
        "import logging\n"
        "import os\n"
        "from app.config.logging import get_logger\n"
        "canary = os.environ['CANARY']\n"
        "log = get_logger('e2e.log_redaction')\n"
        "log.info('api_key=*** ' + canary)\n"
        "try:\n"
        "    raise RuntimeError('boom ' + canary)\n"
        "except RuntimeError:\n"
        "    log.exception('failed')\n"
        "print('DONE')\n"
    )
    env = {
        **os.environ,
        "PYTHONPATH": str(repo_root),
        "CANARY": CANARY,
    }
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(repo_root),
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert "DONE" in result.stdout
    assert CANARY not in result.stdout + result.stderr
    # The traceback stays readable; only the secret disappears.
    assert "RuntimeError" in result.stderr


def test_get_logger_redacts_when_root_was_configured_first():
    """uvicorn/embedding apps may configure root before MOON-AI imports."""
    import app.config.logging as logcfg

    root = logging.getLogger()
    saved_handlers = root.handlers[:]
    saved_level = root.level
    stream = io.StringIO()
    try:
        root.handlers[:] = [logging.StreamHandler(stream)]
        root.setLevel(logging.INFO)
        logcfg.get_logger("preconfigured.root").info("api_key=*** " + CANARY)
        assert CANARY not in stream.getvalue()
        # The record is still emitted, just with the secret gone.
        assert "api_key" in stream.getvalue()
    finally:
        root.handlers[:] = saved_handlers
        root.setLevel(saved_level)


def test_uvicorn_access_record_keeps_structured_args(capture_logs):
    """Regression: redaction used to null uvicorn's access args.

    uvicorn's AccessFormatter unpacks ``record.args`` into five fields, so the
    generic redaction path raised and dropped every access line (with a
    'Logging error' traceback).  The tuple must survive and the path must be
    redacted.
    """
    from uvicorn.logging import AccessFormatter

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(AccessFormatter())
    logger = logging.getLogger("uvicorn.access")
    logger.handlers[:] = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)
    try:
        install_logging_redaction()
        logger.info(
            '%s - "%s %s HTTP/%s" %d',
            "127.0.0.1:5555",
            "GET",
            "/api/health?token=AKIAABCDEFGHIJKLMNOP",
            "HTTP/1.1",
            200,
        )
        out = stream.getvalue()
        assert "Logging error" not in out, out
        assert "GET /api/health?token=***" in out, out
        assert "AKIA" not in out
    finally:
        logger.handlers[:] = []
        handler.close()
