# RC-08 — log redaction (canary evidence)

**Status: done.** Tokens and keys no longer reach log output, enforced by a
logging filter that is attached to the handlers that actually emit records,
with a test suite that uses synthetic canaries shaped like real credentials.

## Why this needed code, not just a test

`app/advanced_platform/redaction.py` already had `redact_text`,
`redact_mapping` and `is_secret`, and observability payloads applied them
(`observability.py`, `errors.py`, `registry.py`, `policy.py`). But there is no
logging configuration anywhere in `app/` or `scripts/` — no `basicConfig`,
`dictConfig`, or `setup_logging` — so nothing ran redaction at the logging
boundary. A test alone would have asserted the helper, not the process.

## Design decision

A handler-level `logging.Filter`, not a logger-level one:

* Logger filters are not applied to records logged by child loggers, so an
  MCP server or SDK logging through its own logger would slip past.
  Handler filters run for every record that reaches that handler, including
  propagated records from any logger.
* The filter formats the exception itself and caches the result on
  `record.exc_text`. `Formatter` honours a precomputed `exc_text`, so a handler
  with its own format string still gets a clean traceback.
* Malformed call args (placeholder/arg count mismatch) must not break logging:
  the filter falls back to redacting the raw `msg` + `args` rendering and clears
  `args`, instead of letting logging print the unredacted values.
* `install_logging_redaction()` is idempotent and covers every handler of the
  target logger plus every existing logger by default, so libraries that
  attached handlers before the call are covered too.
* Limitation, stated plainly: loggers or handlers created *after* the install
  call are not covered automatically. Call it once at process start, after the
  logging configuration is applied (or re-run it — it is cheap and idempotent).

## Changes

| File | Change |
| --- | --- |
| `app/advanced_platform/redaction.py` | Added `RedactingFilter`, `RedactingFormatter`, `redact_record()`, `install_logging_redaction()`, plus module docstring section on logging |
| `tests/test_log_redaction.py` | New: 10 canary tests (below) |

## Canary tests (`tests/test_log_redaction.py`)

Two synthetic canaries — an OpenAI-style key (`sk-live-` + 24 chars) and an
AWS-style access key (`AKIA` + 16 uppercase) — are not live credentials. They
exist so a leak fails the suite.

1. `test_third_party_logger_canary_never_reaches_output` — record logged by a
   logger that does not belong to the app; assert the canary is absent and the
   logger name is still present.
2. `test_exception_traceback_canary_is_redacted` — `logger.exception()` with a
   canary in the message and the exception; assert traceback text is still
   readable (`RuntimeError`) but no canary survives.
3. `test_install_is_idempotent` — second install covers 0 handlers and leaves
   exactly one `RedactingFilter` on the handler.
4. `test_ordinary_prose_is_preserved` — "the token bucket is empty and the
   password policy changed" is untouched (no over-redaction of prose).
5. `test_malformed_args_are_redacted_not_raised` — mismatched placeholders are
   redacted via the fallback, with no `--- Logging error ---` output.
6. `test_handler_on_non_propagating_logger_is_covered` — a logger with
   `propagate = False` and its own handler is covered.
7. `test_install_on_parent_covers_child_loggers` — installing on a parent
   logger protects its children.
8. `test_redacting_formatter_alone` — `RedactingFormatter` with no filter still
   protects output (formatter-only path).
9. `test_structured_payload_is_redacted` — JSON body containing a Bearer token
   is redacted.
10. `test_filter_returns_true_for_every_record` — the filter never drops a
    record and leaves benign rendering intact.

## Verification (this repo, dev venv)

```
pytest tests -q -m "not slow and not e2e"   # 1141 collected, 0 failed, 0 errors, 1 skipped
pytest tests -q -m "slow or e2e"            # 101 collected, 0 failed, 0 errors, 1 skipped
ruff check app/advanced_platform/redaction.py tests/test_log_redaction.py
mypy app/advanced_platform/redaction.py
python -m compileall ... on both files
```

All green. The 12 new tests are in the fast tier and run on every default run.

## Integration

Call once after logging setup, e.g. at process start:

```python
import logging
from app.advanced_platform.redaction import install_logging_redaction

install_logging_redaction()   # root + every existing logger, idempotent
```

For handlers created later, either re-run the call (idempotent) or attach the
formatter directly: `handler.setFormatter(RedactingFormatter(...))`.

## Wiring (where the hook actually lives)

`app/config/logging.py` is the injection point — `main.py` calls `get_logger`
at import, so this runs before the CLI or uvicorn starts:

* `_configure_root()` builds the root handler with a `RedactingFormatter` and
  adds a `RedactingFilter` to it, then calls `install_logging_redaction()`.
* `get_logger()` checks whether root is already redacted; if something else
  (uvicorn, an embedding app) configured root first, it installs the filter
  on those handlers too instead of skipping configuration.
* `main()` calls `install_logging_redaction()` again as a cheap idempotent
  assert before any subcommand logs config, prompts or tool payloads.

`tests/test_log_redaction.py::test_app_logging_root_handler_redacts_end_to_end`
spins up a fresh interpreter through the real `get_logger` path and asserts a
canary in both a message and an exception traceback is gone while the
traceback stays readable; `test_get_logger_redacts_when_root_was_configured_first`
covers the "root configured before us" case.

## Residual risk

* Pattern-based redaction is best-effort. A secret printed with an unrecognized
  key and no recognizable shape (e.g. a bare token with no `key=value` and no
  provider prefix) can still pass. The canary suite proves known shapes are
  caught, not that every possible secret is.
* Capture that bypasses `logging` entirely (raw `print`, a library writing to
  its own stream) is outside this boundary.
* This does not redact files, HTTP responses, or model payloads — only log
  records, matching RC-08's scope.