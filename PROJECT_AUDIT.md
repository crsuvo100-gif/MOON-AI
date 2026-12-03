# PROJECT_AUDIT.md — MOON-AI verification snapshot

Recorded: 2026-12-03 (post-P0/P1). Authority: `PROJECT_STATUS.md` (state) and this
file (evidence). No source code was modified for this document.

## 1. Scope and method

- Read-only inspection of the working tree at `/home/meow/Projects/MOON-AI`.
- Ground truth: git history, module inventory, runtime probes, and the real
  `pytest` / rebuild outputs in `reports/`.
- Where a claim could not be checked from code or from a live probe, it is
  recorded as **unverified** rather than assumed healthy.

## 2. Verified state (measured, not asserted)

| Check | Result | Evidence |
| --- | --- | --- |
| Git | branch `build/remote-setup`, HEAD `bf1f71a`, clean at snapshot start | `git status -sb` |
| Python | 3.14.10 in `.venv`; project declares ≥3.10 | `.venv/bin/python -V` |
| Test suite | **1057 passed, 0 failed** (`pytest tests -q`) | `reports/pytest_full_231906.log` |
| Compile | `compileall` clean on the working tree (rebuild gate) | `reports/rebuild-20261203-224424.log` |
| Rebuild pipeline | last run green: `REBUILD OK`, 21/21 smoke checks, 15/15 extensions | rebuild logs |
| API health | `GET /api/health` → **200** on `127.0.0.1:8777` | live probe |
| API surface | 86 route definitions (`@app`/`@router` + methods) | grep over `app/` |
| Agents | 48 Python modules in 4 subdirectories under `app/agents`; staging area holds 430 entries | `find`/`ls` |
| Data stores | `data/executions.db` (61 KB) and `.ori/state.sqlite` (ad-hoc, no migrations dir) | `ls -la` |

## 3. Findings

### F-01 — Duplicated source tree (medium)
`_MERGED_FROM_OUTER_MOON_AI/` is a full copy (own venv, pytest cache) and
`build/` holds 394 Python files. Nothing in the audit proves which copy the
installed package imports. **Decision required**, not a code change: declare
root canonical; archive (do not delete) the rest.

### F-02 — Unclassified data directory (medium)
`data/` contains 2,672 files, 1,075 of them `.py`. Most are almost certainly
runtime data/fixtures, but the mix is undocumented, which makes packaging and
cleanup dangerous until classified.

### F-03 — Documented-but-unwired voice (low / known gap)
`app/voice.py` and `app/voice_engine.py` exist; the CLI/Makefile expose no
standalone voice workflow. README-level claims must not imply otherwise.

### F-04 — Persistence without versioning or backup story (medium)
Two SQLite stores, no migration directory, no backup command in the Makefile.
Schema drift is possible; there is no supported restore path.

### F-05 — Auth is policy, not a default (documented correctly)
`PROJECT_STATUS.md` states auth is **off by default** for local use and that
`MOON_TERMINAL_TOKEN` (plus two legacy aliases) enables the gate, including
command-execution surfaces. `/api/health` and `/health` are intentionally
public. Risk is deployment shape only: never expose port 8777 beyond loopback
without a token.

### F-06 — Toolchain skew (low)
Two venvs (`.venv`, `.venv.moon-ai`), two ruff cache versions, no lockfile.
Makes "what is installed" ambiguous; does not affect the measured results.
**Also found:** `.venv/bin/pip` is unusable — its shebang points at
`python3.143.14`, which does not exist; use `.venv/bin/python -m pip`.

### F-07 — Root clutter (low)
`.probe_*.py`, `tmp_*.py`, `moon_workflow_complete`, `.git.moon-preserved`,
`CYCLONE_TERMINAL_AI_V10/` — 8 scratch markers. Cosmetic until something
assumes they are real.

### F-08 — Test surface is healthy but flat (low)
1057 tests pass in a single `tests/` tree; no unit/integration/E2E split and
no coverage gate. Volume is good; tiering is missing.

### F-09 — Docs and code agree on the build, not on the product
`docs/` is extensive (audit, architecture, config, deploy, security, release),
but there is no requirements traceability matrix from README claims to
implementation + test + evidence. That gap is this P0 deliverable.

## 4. Risks (carried forward)

1. Editing the wrong tree of the duplicate (highest-probability wasted work).
2. Destructive cleanup or DB migration without backup.
3. "Works" claims that depend on Ollama/`qwen3:0.6b` or on localhost binding.
4. Agent orchestration regressions — keep changes one logical commit each.
5. Any cleanup that touches `data/executions.db` or `.ori/state.sqlite`.

## 5. Explicitly not verified here

Live browser HUD, Telegram/ACP bridges, cloud provider keys, clean-wheel install
from an empty venv, systemd units (historically pointed at the removed
`/home/meow/Projects/MOON` path), and the default model's real agent quality.

## 6. Gates

P0 is complete when this file plus `FEATURE_INVENTORY.md`,
`REQUIREMENTS_TRACEABILITY.md` and `NEXT_STEPS.md` exist and agree with each
other. P1 requires a fresh baseline table (see `TEST_REPORT.md`). No P2+
destructive or source-changing step runs before those gates are accepted.