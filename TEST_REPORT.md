# MOON-AI — Verification / Test Report

**Date:** 2026-11-28 · **Root:** `/home/meow/Projects/MOON-AI`
All commands below were executed locally; no remote or destructive git operation was performed.

## Commands and results

| Check | Command | Result |
| --- | --- | --- |
| Compile | `.venv/bin/python -m compileall -q app moon main.py cli.py` | exit 0 |
| Full suite | `.venv/bin/python -m pytest tests -o addopts='' -q --tb=no` | **1050 passed, 1 skipped, 1 warning in 171.81s** (exit 0) |
| Auth aliases | `.venv/bin/python -m pytest tests/unit/test_terminal_token_config.py tests/unit/test_gateway_auth_binding.py -o addopts='' -q` | 7 new + 17 related tests pass |
| OpenAPI IDs | `.venv/bin/python -m pytest tests/unit/test_openapi_operation_ids.py -o addopts='' -q` | pass (94 unique / 94 operations) |
| Doctor | `.venv/bin/python -m moon doctor` | exit 0; **16 PASS / 0 WARN / 0 FAIL**, RESULT: PASS |
| Docker config | `python -c "import yaml; yaml.safe_load(open('docker-compose.yml'))"` | parses; CMD is `uvicorn app.terminal_interface:app --host 0.0.0.0 --port 8777` |

## Warning (non-blocking)

`pandas` reports `bottleneck 1.4.2` older than its recommended `1.5.0`.
This is an optional accelerator warning only; all tests pass.

## Evidence files

- `reports/run_report_2026-11-28.md` — doctor run artifact (pre/post-fix history in git-untracked form).
- Regression tests added: `tests/unit/test_terminal_token_config.py`, `tests/unit/test_openapi_operation_ids.py`.

## What was NOT verified

- Container startup with a live Docker daemon (docker CLI not available in this environment).
  Dockerfile/compose were validated by inspection and YAML parsing only.
- Live HUD, Telegram, ACP, cloud providers, clean-wheel install, systemd units.

---

## 2026-12-03 re-run (P0/P1 baseline, post-factory-CLI)

Command: `.venv/bin/python -m pytest tests -q -p no:cacheprovider`
Result: **1057 passed, 0 failed** (exit 0). The delta vs the 2026-11-28 run
(1050 passed, 1 skipped) is the new `tests/unit/test_agent_factory_cli.py`
coverage for `app/agent_factory/cli.py` (status/list/gc dry-run).

Additional checks in this pass:

| Check | Result |
| --- | --- |
| `GET /api/health` on `127.0.0.1:8777` | 200 (server already running) |
| Route surface | 86 `@app`/`@router` method definitions |
| Agents | 48 Python modules in 4 subdirectories under `app/agents/` |
| Factory staging | 430 entries in `data/agents/staging` |
| `data/` inventory | 2,672 files, 1,075 `.py` (unclassified — see `PROJECT_AUDIT.md` F-02) |

Logs: `reports/pytest_full_231906.log` (full progress). No failures were
hidden by summary flags; the run was also executed with `--tb=line`.

Not re-run here: clean-venv install (R-03), Docker daemon, live HUD.

Baseline artifact: `reports/baseline_pytest.log` (background run, exit 0,
1050 dots = 1050 passed) — reproduces the pre-CLI baseline exactly, so the
+7 delta is attributable to the new test file alone.

## 2026-12-03 R-02: DB backup + restore drill (non-destructive)

New tooling: `scripts/db_backup.py` (backup/list/verify) and
`scripts/db_restore_drill.py` (restore drill), plus `make db-backup`,
`make db-verify`, `make db-drill`. `/backups/` added to `.gitignore`.

Result: backup of `data/executions.db` (116 rows) and `.ori/state.sqlite`
(0 rows) written to `backups/20261203T234556Z/`; both integrity checks ok;
drill restored both and re-verified SHA-256, integrity and row counts —
**PASS**, live hashes unchanged before/after. Report: `reports/db_restore_drill.md`.

What was deliberately not done: no move/delete of the duplicate tree (R-01
part 2), no migration of either database, no writes to `.ori/state.sqlite`.
