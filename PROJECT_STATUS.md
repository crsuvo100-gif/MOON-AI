# MOON-AI — Current Project Status

**Verified:** 2026-11-28 · **Branch:** `main` · **HEAD at audit:** `7e8a8f2`
**Canonical root:** `/home/meow/Projects/MOON-AI` (the older `/home/meow/Projects/MOON`
path in historical documents no longer exists).

This file supersedes stale path/branch/test-count claims in `gap_analysis.md`,
`DISCOVERY_REPORT.md` and the dated reports under `docs/` and `reports/`.

## Measured facts

| Item | Measured value |
| --- | --- |
| Python | 3.14.10 (repo `.venv`) |
| Test suite | 1051 collected: **1050 passed, 1 skipped** (exit 0) |
| OpenAPI | 94 operations, 94 unique operation IDs, 0 duplicates |
| `python -m moon doctor` | **16 PASS / 0 WARN / 0 FAIL**, RESULT: PASS |
| Agents / tools | 41 agents, 41 tools registered |
| Model runtime | Ollama reachable at `127.0.0.1:11434`, 4 models ready |
| Secrets | No live credentials found in tracked text; matches were placeholders/test fixtures |

## Functional inventory

Working and verified: CLI (`run`, `doctor`, `status`, `backup`, `restore`, `models`),
41 agents + 41 tools, orchestrator, memory API, WS/REST terminal, CYCLONE proxy,
application interface, auth middleware, SQLite persistence, full pytest suite.

Not verified in this pass: live browser HUD, Telegram bridge, ACP bridge, cloud
provider integrations, clean-wheel install, systemd units (historically pointed
at the removed `/home/meow/Projects/MOON` path — see `reports/run_report_2026-11-28.md`).

## Security posture

Auth is intentionally OFF by default for local use. Token gate is enabled by
setting `MOON_TERMINAL_TOKEN` (legacy aliases `MOON-AI_TERMINAL_TOKEN` and
`TERMINAL_ACCESS_TOKEN` are still accepted). CORS defaults to `http://127.0.0.1:8777`.
Command-execution surfaces are behind the same token gate.

## Stage B fixes applied

| ID | Fix |
| --- | --- |
| D-01 | Documented env var now actually enables the terminal token gate (aliases + resolver). |
| D-02 | Docker CMD serves the API on `0.0.0.0:8777`; compose volumes, Ollama env and liveness healthcheck corrected. |
| D-03 | Unique OpenAPI operation IDs for all `/api/*` and `/moon/*` proxy methods. |
| D-04 | Duplicate/conflicting dependency bounds removed from `requirements.txt`. |
| D-05 | This status file + `TEST_REPORT.md` provide an authoritative, measured snapshot. |
| D-06 | `doctor` creates missing runtime dirs; SQLite connections closed via finalizer. |

See `TEST_REPORT.md` for exact commands and evidence.

## Resume log (2026-12-04)

P0 documentation gate completed and merged (see `FEATURE_INVENTORY.md`,
`PROJECT_AUDIT.md`, commit `64b6dd6`). Then:

| ID | Item | Result |
| --- | --- | --- |
| R-07 | Agent memory isolation | Done — new `tests/test_memory_isolation.py`, 3 tests: separate store backends never share rows (storage-layer check, not just the query filter), explicit store bypasses the default singleton, and one shared backend still isolates by agent in both directions. Full suite **1064 passed** (exit 0). |
| R-03 | Clean-venv install proof | Done — fresh venv (Python 3.14.10, 47 packages) + `pip install -r requirements.txt`, full suite: **1065 collected, 0 failed, 0 errors, 2 skipped** (exit 0). The extra skip vs the dev venv is `tests/test_computer_use.py`, which skips when the Playwright driver is unreachable; both skips are documented optional engines, not missing runtime deps. The documented `--timeout` commands are now installable from a clean install: `pytest-timeout>=2.4` is declared in `pyproject.toml`, `requirements.txt`, and `requirements.lock`, and the CI editable install picks it up. Verified with a scratch-target install: `pytest -q --timeout=120` on the full suite gives **1095 passed, 2 skipped** in 193s. Re-verified after the sys.path fix (see next row): clean venv fast tier 964/0/0/1 in 15.9s and `-m "slow or e2e"` 102/0/0/2 in 176.3s, union 1066. Caveat now closed: `tests/test_imports.py` no longer injects the repo's `.venv` site-packages, which previously shadowed the repo `plugins/loader.py` with the stale non-editable 0.1.0 copy and made this one test fail only in the clean venv. |
| R-08 | RC-01 test tiering | Done — no files moved: `tests/conftest.py` tags every collected item with `unit` / `integration` / `slow` / `e2e` (`_E2E_FILES` / `_SLOW_FILES`, hand-written markers win), so the default run is the fast tier. CI and `make test` run the fast tier then `-m "slow or e2e"`. Measured: fast 963 passed / 1 skipped (22.4s), slow 78 / 1 (113s), e2e 23 / 1 (56s); union exactly **1065**, so narrowing loses nothing. Fixed the stale "130 tests" figure in `docs/DEVELOPMENT.md` and documented the tiers there. |
| R-02 | SQLite versioning + backup/restore | Done — the backup/restore machinery now records and enforces the schema version. New `scripts/db_version.py` (`check` read-only, `stamp` needs an explicit `--db` and refuses the two live stores without `--allow-live`); `db_backup.py` writes `schema_version` into each manifest entry; `db_restore_drill.py` compares it on restore and exits non-zero on mismatch. Verified end-to-end **on copies only**: stamp → backup → drill **PASS** (exit 0), schema column `1` on both files; negative case (table dropped from the backup) **FAILs** (exit 1), so the check is real; live hashes unchanged before/after. Live stamping was approved and completed: pre-stamp backup `20261205T192618Z`, post-stamp backup `20261205T193437Z`; both live stores now report `schema_version=1` and `check` exits 0. Data intact: 152 `executions`, 0 `ori_kv`; the only delta is the `schema_version` table. Post-stamp restore drill PASS with live hashes identical before/after. Docs: new "Backups and Restore Drills" section in `docs/DEVELOPMENT.md`. |

| R-09 | Final build + full suite | Done — `make catalogue` reports BUILD OK (307 records: 142 master_tool, 37 rat_reference, 46 device_family, 10 workflow_phase, 12 governance_control, 14 glossary_term, 22 inventory_field, 11 research_reference, 13 start_here) and RUNTIME OK, with no diff after the build. Full suite **1095 passed, 2 skipped** (1097 collected, 210s, `--timeout=120`); fast 996 + slow/e2e 101 = 1097 collected, so the CI tiers cover every full-suite ID. Clean-venv **1065 collected, 0 failed, 0 errors, 2 skipped**. Pushed to `origin/main`; `main` is up to date (0/0). All commits on `main` now show valid signature verification on GitHub. The initial pushes required ruleset bypasses because the SSH signing key was not yet registered as a GitHub signing key; no force-push or history rewrite was performed. `origin` is now HTTPS (`https://github.com/crsuvo100-gif/MOON-AI.git`) with the `gh` credential helper; the SSH key is registered as a signing key, not as an SSH authentication key. Post-stamp full suite: **1096 passed, 1 skipped** (218s, `--timeout=120`), run after R-02 live stamping; R-02 live stamping is complete and this is the final full-suite result. The 1095/2 figure above is the pre-stamp run. |

The date-stamped snapshot above remains accurate for HEAD `7e8a8f2`; this log is
where later measurements are recorded rather than rewriting old numbers.
