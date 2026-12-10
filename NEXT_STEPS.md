# NEXT_STEPS.md — the remaining wall, ranked

Status at recording time: P0 documentation complete, P1 baseline re-run
(1142 passed, 1 skipped, 0 failed on the fast tier; 100 passed, 1 skipped on
slow/e2e). Everything below is ordered by "must happen before you trust
the system" → "should happen" → "nice to have". Nothing here is work already
claimed as done unless the evidence column points at a file.

Legend: **R** = required (blocks a trustworthy release) · **Rec** = recommended
(quality/hygiene) · **Miss** = missing capability.

## Required (R)

| ID | Item | Action | Gate before doing |
| --- | --- | --- | --- |
| R-01 | Declare the canonical tree | Root is canonical; move/archive (never delete) `_MERGED_FROM_OUTER_MOON_AI/` and decide `build/`'s role in one sentence in `docs/ARCHITECTURE.md` | Human approval — it is destructive |
| R-02 | SQLite versioning + backup/restore | Add a schema-version table, a backup command (timestamped copy + integrity check), and a restore note; apply to both `data/executions.db` and `.ori/state.sqlite` | Backups must be verified by a restore drill on a copy first. **Tooling + drill done (verified on copies, negative case fails correctly); the version table itself is not yet written to either live store** — that is a live-data migration and needs a separate approval. |
| R-03 | Clean-venv reproducibility | `pip install -r requirements.txt` in an empty venv, run the suite, record the diff vs the dev venv | **done** — `reports/clean-venv-repro.md`; also fixed a real gap (`flask`, `flask-socketio` were missing from requirements.txt). Fast + slow/e2e tiers and 21/21 smoke pass in a clean venv. |
| R-04 | Secret/dependency hygiene | `gitleaks`-style scan of tracked files; `pip audit` against the pinned set; document that `.env` is untracked | **done** — `reports/security-hygiene.md`: no live credentials (only truncated test fixtures), `pip-audit` clean, `.env` untracked/ignored |
| R-05 | Voice decision | Either add a real `voice` CLI subcommand or remove the implication from README/docs | Product decision: is voice in scope? |
| R-06 | E2E for R-03/R-04 | One scripted flow: submit task → permission gate → result; one learning cycle with a recorded assertion | A deterministic test double for the model |
| R-07 | Memory isolation test | Two agents, separate stores, prove no bleed | **done** — `tests/test_memory_isolation.py`, 3 tests: separate `LocalMemoryStore` per agent (no bleed), shared backend still scopes by agent, explicit shared store still readable cross-agent. Green. |

## Recommended (Rec)

| ID | Item | Action |
| --- | --- | --- |
| RC-01 | Test tiering | **done** — markers applied at collection (`unit` / `integration` / `slow` / `e2e`, no files moved); default run is the fast tier, `-m slow` / `-m e2e` opt in, CI runs both |
| RC-02 | Coverage gate | Baseline only: 51% repo-wide (36,494 statements, 17,952 missed), security-critical modules 84%/77%; no threshold set yet — staged gate proposed | **done (baseline)** — `reports/coverage-baseline.md`; threshold deferred until R-06 adds the E2E + model double that `app/brain` and `app/api` need |
| RC-03 | Lockfile | `requirements.lock` generated from the working venv (231 pins) — **done**; still needs the clean-venv install proof from R-03 |
| RC-04 | Toolchain hygiene | One venv, one ruff version, clear caches; document it in `docs/DEVELOPMENT.md` | **done** — `docs/DEVELOPMENT.md` "## Toolchain" now states: one repo venv for everything (`python -m pytest/ruff/mypy`, never the system interpreter), ruff check + format --check, optional non-gating mypy, cache files (`.pytest_cache/`, `.ruff_cache/`, `.coverage`) are gitignored and what to clear when runs look stale, `requirements.lock` vs loose `requirements.txt`, and pytest-cov as dev-only. |
| RC-05 | Docs completeness | `docs/ARCHITECTURE.md`, `DEPLOY.md`, `SECURITY.md` exist; add a runbook for "API up but agents not" and for backup/restore | **done** — the three docs existed; `docs/RUNBOOKS.md` (4.3 KB) adds the "API up but agents not" runbook (probe → model reachability → queue/worker → logs → reset with a snapshot first) and the backup/restore runbook (`python main.py backup` → `backups/moon_<timestamp>`, `restore <snapshot>`, `--confirm-overwrite`, post-restore verification, cadence). `docs/TROUBLESHOOTING.md` links to it. |
| RC-06 | Error-shape consistency | Confirm every `/api/*` failure returns the same JSON envelope; fix outliers | **done** — all 30 route-level 401s now return `{"error": "Unauthorized", "status": 401}`; `app/api/errors.py::install_error_handlers(app)` normalizes Starlette 401/404/405 and FastAPI 422 to the same envelope (`tests/test_api_error_shape.py`, 6 tests). Also fixed a real auth hole found while writing them: `app/api/gateway.py` had a stub `_token_ok` returning `bool(TERMINAL_TOKEN)`, so a configured token accepted every request and an unset one required none; it now delegates to `app.terminal_interface._token_ok` (lazy import) with the router token falling back to the interface token. |
| RC-07 | Config validation | Fail fast on missing required env vars at startup, with a clear message (not a traceback in the middle of a request) | **done** — `app/config/validate.py::validate_startup_config()` checks environment/log level/model base URL/max tokens/temperature and, in production, that `MOON_TERMINAL_TOKEN` is set and >= 16 chars (with the `openssl rand -hex 32` hint). Wired into a `startup` event on the real app in `app/terminal_interface.py`, which raises `RuntimeError` listing every problem — a misconfigured deploy now fails at boot/health instead of serving unauthenticated or half-working. `tests/test_config_validation.py`, 13 tests (defaults, production token guards, bad URL/temperature/max_tokens/log level/environment, multi-problem reporting, the real pydantic `Settings` object, and the startup handler booting in dev and refusing in production). **Verified live:** a production boot with the token unset exits 3 with `RuntimeError: MOON-AI refusing to start with an invalid configuration: MOON_TERMINAL_TOKEN is not set ...` and never binds a port (`HTTP=000`); with a token, the same app answers 200 with the bearer and 401 without it on `/api/interface/version`, and 404 on an unknown route when authenticated. Note the env variable is `ENVIRONMENT` (unprefixed `environment` field, no `env_prefix`), not `MOON_ENV` — see the correction in `docs/DEVELOPMENT.md`. |
| RC-08 | Log redaction | Ensure tokens/keys never reach logs; add a test that canaries a token | **done** — `install_logging_redaction()` / `RedactingFilter` / `RedactingFormatter` in `app/advanced_platform/redaction.py` (handler-level, idempotent, exception text redacted); `tests/test_log_redaction.py`, 12 canary tests incl. a fresh-interpreter end-to-end run through the real `get_logger` path, the pre-configured-root case, third-party loggers, tracebacks, malformed args and non-propagating handlers. `reports/log-redaction.md`. |

## Missing (Miss) — not promised, so not broken

| ID | Item | Why it matters | Cost |
| --- | --- | --- | --- |
| M-01 | Voice CLI | README-level expectation; currently no wired path | Small if scope is "status + say" |
| M-02 | Metrics/health depth | `/api/health` exists; no dependency graph or SLO signal | Small |
| M-03 | Structured logging | Ops triage | Medium |
| M-04 | First-class release artifact | Clean wheel + SBOM | Medium |

## Explicitly out of scope without new approval

Deleting any duplicate, venv, cache, or DB; migrating either SQLite store;
pushing to `origin`; changing the bind address from loopback; weakening the
auth default. Each of those is a one-way door and needs a separate yes.

## Next 90 minutes of work (if approved)

1. R-03 clean-venv install + record result (read-only). **done** — 1065 collected, 0 failed, 0 errors, 2 skipped.
2. R-07 memory isolation test. **done** — 3 new tests in `tests/test_memory_isolation.py`; full fast tier 1140 passed, 1 skipped, 0 failed.
3. RC-01 test tiering split with the full suite still green. **done** — 1064 passed + 1 skipped across the three tiers: fast 963/1 in 22.4s, slow 78/1 in 113s, e2e 23/1 in 56s. Union is exactly 1065, so nothing is lost by narrowing.
4. R-02 backup/restore, starting from a copy of both SQLite files. **done (tooling + drill on copies)**: snapshot includes `.ori/state.sqlite`, `data/executions.db`, `data/agents/agent_factory.db` and every other `*.sqlite`/`.db` store as consistent single files (hot WAL included, no `-wal`/`-shm` sidecars in the snapshot); every backup records each store's `user_version`/`schema_version` (read-only, immutable when no sidecar) in `BACKUP_MANIFEST.txt` under `sqlite_schema_versions:`; restore refuses to overwrite existing runtime files unless `confirmed=True`/`--confirm-overwrite`, warns on stderr when a snapshot's schema is newer than the live store, and drops stale live `-wal`/`-shm` sidecars next to a restored database so old frames cannot be replayed. 17 tests in `tests/test_runtime_backup_restore.py`; full fast tier 1172 passed / 1 skipped / 0 failed; `ruff` + `mypy` clean; coverage 51.04% repo-wide with `app/runtime/backup.py` at 84%. Drills: scratch restore (364 items, `.ori/state.sqlite` byte-identical) and a hot-WAL drill (snapshot before a late commit → restore over a tree holding that commit in a hot WAL → late row gone, sidecars dropped). Applying the version table to the two live stores is a migration of live data and waits for a separate go-ahead.
5. RC-08 log redaction. **done** — `install_logging_redaction()` + handler-level filter/formatter in `app/advanced_platform/redaction.py`, wired into `app/config/logging.py::_configure_root()` and `main()`; 12 canary tests in `tests/test_log_redaction.py` (incl. a fresh-interpreter end-to-end test through the real `get_logger` path and the "root configured before us" case). Full fast tier 1142 passed / 1 skipped / 0 failed; slow+e2e 100 passed / 1 skipped / 0 failed; `ruff` + `mypy` clean. Write-up: `reports/log-redaction.md`. Coverage baseline recorded separately: 51% repo-wide (`reports/coverage-baseline.md`); RC-02 threshold still unset.
6. RC-06 error-shape consistency. **done** — unified 401 body at 30 sites, `app/api/errors.py` app-wide handler for 401/404/405/422, 6 contract tests; and a real auth fix in `app/api/gateway.py` (stub `_token_ok` → delegate to `app.terminal_interface._token_ok`, token fallback). Full fast tier 1143 passed / 1 skipped / 0 failed; slow+e2e 100 passed / 1 skipped / 0 failed; `ruff` + `mypy` clean.