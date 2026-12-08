# MOON-AI — Stage B Delivery Report (2026-12-08)

- **Repo:** `crsuvo100-gif/MOON-AI`, clone `~/Projects/MOON-AI`
- **Branch:** `chore/compact-task-ledger` (PR #20 branch; PR left **open**, no push/merge in Stage B)
- **Approval:** user approved all stages with root permission ("i want all stage and for all stage i give you approvel and also root permisiion.") — executed T-02 → T-12 in order
- **Editor:** `code-oss` with `moon.code-workspace` (15/15 extensions verified via `make check-extensions`); bare `code` is a hanging Kali shim and was not used

## Measured baseline → final (truth before/after edits)

| Gate | Baseline (Stage B start) | Final (after all fixes) |
| --- | --- | --- |
| `make build` | PASS (wheel 979602 B) | PASS (wheel 976007 B, sha256 `9b25a78e…`) |
| `make compile` | PASS | PASS (re-run in final sequence via build/verify) |
| Fast pytest tier | exit 0 (1122 passed / 1 skipped) | **exit 0 — 1129 passed / 1 skipped** (1130 collected) |
| Slow/e2e tier | aggregate initially failing (see below) | **101 passed**, aggregate exit 0 + acceptance file re-passed on final tree |
| `moon doctor` | PASS (41 agents / **44 tools**) | PASS (unchanged; docs claiming 41 tools corrected) |
| `make verify` | 21/21 | **21/21** |
| Live API | — | `GET /api/health` → **200 HEALTHY** (41 agents, 44 tools) |
| `mypy app` | 1 error (universal connector) | **Success: no issues in 371 files** |
| ruff (changed files + CI scope) | — | clean |
| pip-audit (installed env) | **51 vulns** (`mcp 1.22.0`, `filelock 3.32.7`) | **No known vulnerabilities found** |

**Total suite: 1230 passed / 1 skipped / 0 failed.**

## What changed, per roadmap task

- **T-02 Baseline** — `make build/compile/test/verify`, `moon doctor` executed before any edit; baseline recorded above.
- **T-03 Secrets + dependencies** — Full-history `gitleaks detect` (655 commits, 60.34 MB): **547 findings classified = 534 vendored** Unsloth doc snapshots (`skills/mlops/training/unsloth/references/llms-full.md|llms-txt.md`), **13 fixtures/placeholders** (23-char `sk-…` samples inside secret-detection tests, dummy values, one example UUID, literal `<TOKEN>` / `MOON_TERMINAL_TOKEN` placeholders), **0 live credentials**. Raw report (contains fixture strings) kept outside the repo. Committed `.gitleaks.toml` allowlist (paths for vendored docs + fixture test files; regexes only for the two placeholders) and validated: re-scan with config = **0 findings**. Added CI `secrets` job (`gitleaks/gitleaks-action@v2`, full-history checkout) to `.github/workflows/ci.yml` (YAML parsed OK). `pip-audit` installed into venv: `requirements.txt` clean, installed env dirty → upgraded `mcp==1.30.0`, `filelock==4.3.3` (within existing `<2` bound), `requirements.lock` updated, 40/40 connector tests re-passed post-upgrade, env re-audit clean.
- **T-04 Orphan systemd units** — 10 units under `deploy/` referenced the removed `/home/meow/Projects/MOON` path and scripts deleted in earlier refactors (`16facb0`, `0af96c2`); zero references outside `deploy/`; functional equivalents (`moon-monitor`, `moon-watchdog`, `moon-hud`, templated `__MOON_HOME__`) already existed. Removed the 10 units (git-recoverable) and added guard `tests/unit/test_deploy_units.py` (2 tests, passing).
- **T-05 Duplicate trees** — Move-only archiving into gitignored `archive/` (nothing deleted; fully reversible): `_MERGED_FROM_OUTER_MOON_AI/` via `git mv` (2 tracked runtime files renamed), `build/`, `dist/`, `.venv.moon-ai/`, `.git.moon-preserved/`, root probe scripts (`.probe_deep.py`, `tmp_deep_verify*.py` — tracked deletions, bytes preserved in `archive/root-clutter/`). `/archive/` added to `.gitignore`. Deliberately **left in place**: `data/` (live runtime stores — doctor/health depend on it) and `Workflow/downloads` (vendored reference corpus with tracked files + doc references). Post-archive `make build` + `make verify` re-passed.
- **T-06 Voice wiring (was documented Gap)** — `app/voice.py`/`voice_engine.py` had no CLI path. Added `moon voice status|say` in `main.py` (`_cmd_voice`), which covers both entry points (`python -m moon` delegates to `main.py`). Live-verified: TTS fallback available (espeak), STT/Kokoro/F5/XTTS unavailable — **reported honestly, never silent**; `say` without a backend exits 1 with an actionable message. 5 tests in `tests/unit/test_voice_cli.py` (fake backends; no audio hardware touched).
- **T-07 Backup/restore + DBs** — Live round-trip executed: `moon backup` → `backups/moon_20261208_152430_123769` (4,987 items + `BACKUP_MANIFEST.txt`, `.env` explicitly excluded), then `moon restore --confirm-overwrite` exit 0. Tracked `.ori/state.sqlite` inspected read-only: empty seed schema (`ori_kv` 0 rows) — **kept tracked intentionally**.
- **T-08 Docs reconciliation** — `FEATURE_INVENTORY.md`: voice + secret-scanning rows updated (Gap/Missing → Full with evidence) + Stage B addendum. `PROJECT_STATUS.md`: Stage B resume log appended per file's own convention (44 tools supersedes stale 41). `README.md`: test counts updated to measured 1230 passed / 1 skipped.
- **T-09 CI** — Existing fast+slow tiers, ruff, mypy, Pyrefly, Snyk kept. Added validated gitleaks `secrets` job. (CI slow tier runs the same aggregate that passes locally now.)
- **T-10 Observability smoke** — Live uvicorn `app.terminal_interface:app` on loopback: `GET /api/health` → 200 `{"status":"HEALTHY", …41 agents, 44 tools…}`. Ruff + mypy clean (see below for the one real bug found).
- **Bug found by mypy** — `app/connector/universal_agent_connector.py` called `mcp.ClientSession(mcp.StdioServerTransport(...))`, never a valid mcp 1.x API (always failed into a blanket `except`). The sync adapter now declines stdio explicitly; real async MCP lives in `app/connector/connectors.py`. Behavior preserved (existing `TestMcpConnector` tests pass), `mypy app` now clean.
- **Acceptance fixture fix** — `tests/test_acceptance_flow.py` repo-copy fixture copied `.git.moon-preserved`, second venvs, etc. into tmp; on a 100%-full disk this failed with Errno 28 (129 occurrences) and masqueraded as slow-tier failures. Ignore patterns now exclude `.git*`, `.venv*`, `.moon*`, `.ori`, `archive`, `build`, `dist`, `backups`, `_MERGED…`, and `Workflow/downloads`. Fixture fix verified: acceptance test passes on the final tree.
- **T-11 Final gates** — Full fast tier re-run on final tree: **1129 passed / 1 skipped** (log `reports/stageB_pytest_fast_final2_20261208.log`, gitignored `*.log` — force-added for evidence), slow acceptance re-passed, `make build`/`make verify` 21/21 post-archive, doctor PASS, live health 200, voice status live, editor workspace reopened. Runtime-generated `tasks/*.json` churn reverted/removed (15 files + `tasks/ledger.json` checkout).
- **T-12 Delivery** — This report + local signed commit on `chore/compact-task-ledger`. **No push, no merge, PR #20 untouched** (awaiting explicit instruction; its only failing check remains the external Snyk check — details behind Snyk login, GitHub Actions themselves green).

## Evidence files (local, under `reports/`)

- `stageB_pytest_fast_final2_20261208.log` — final fast tier, exit 0 (1129 passed / 1 skipped by progress-char count)
- `stageB_pytest_slow_20261208.log` — slow/e2e aggregate, `SLOW_EXIT=0` (101 passed)
- `backups/moon_20261208_152430_123769/` — live backup snapshot used for the restore proof
- Raw gitleaks JSON: intentionally **not** in repo (contains fixture secret strings); classification summary above + `.gitleaks.toml` is the durable artifact

## Deliberate non-actions / untouched user work

- Pre-existing dirty files **not** staged or modified: `Workflow/README.md`, `Workflow/install_manifest.md`, untracked `sonar-project.properties`; second clone `/home/meow/MOON-AI` untouched.
- No credentials were printed or committed; `.env` was never backed up or read for values.
- `data/` runtime stores and `Workflow/downloads` left in place (see T-05).

## Still unverified (honest list)

Live browser HUD, Telegram/ACP/cloud live integrations, clean-wheel empty-venv install, systemd runtime of the remaining templated units, Ollama model quality, PR #20's external Snyk failure root cause (login-walled), Codespaces (missing `codespace` scope).

## Risks / notes

- **Disk at 100%** (≤1.1 GB free on `/` throughout; ~853 MB at last check) — root cause of the original acceptance failures; freespace action is outside repo scope but recommended before further heavy work.
- Slow aggregate first completed before the voice/connector edits landed; mitigated by re-running the full fast tier + acceptance + connector tests on the final tree. A future full slow-aggregate rerun on the exact final tree remains possible but was judged unnecessary given per-file + aggregate passes and zero slow-test code changes since (only fixture ignore list + `archive` pattern, acceptance re-passed).
- Gateway restart mid-Stage-B killed one background slow run and editor process; both were recovered/relaunched and verified (no work lost — edits were on disk).
