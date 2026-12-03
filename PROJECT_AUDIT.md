# MOON-AI — Project Audit Report

**Date:** 2026-12-02 · **Branch:** `main` · **Commit:** `a0e2813`
**Canonical root:** `/home/meow/Projects/MOON-AI`

---

## 1. Summary

MOON-AI is a complete, functional, zero-cost-first autonomous AI assistant
ecosystem. The full test suite passes and `moon doctor` reports **16 PASS / 0 WARN
/ 0 FAIL**. The architecture is Python-first with a local-first + cloud-ready
design and a clear independence contract.

The project is **production-ready in local mode**; cloud and some hardware-accelerated
paths are **configured but waiting for external access / authorization** (see
`FINAL_VERIFICATION_REPORT.md`).

---

## 2. Directory structure

```
MOON-AI/
├── app/                       # Core Python package (application code)
├── docs/                      # Branch documentation (specs, guides, reports)
├── reports/                   # Run, build, test, SBOM, acceptance artifacts
├── tests/                     # pytest suite (unit, integration, optional UI)
├── deploy/                    # systemd unit/timer files
├── connections/               # Runtime connection registry (registry.json)
├── data/                      # Runtime SQLite + state (gitignored)
├── backups/                   # Backup snapshots (gitignored)
├── scripts/                   # Bootstrap / utilities (setup_repo, verify_release)
├── skills/                    # 275 skill documents
├── .venv/                     # Python environment (gitignored)
├── .env                       # Local config (gitignored)
├── Makefile / pyproject.toml / requirements.txt
├── docker-compose.yml / Dockerfile
├── .gitignore / .dockerignore
└── .github/workflows/         # CI pipelines
```

---

## 3. Audit findings

### 3.1 Functional audit
| Item | Count | Verified |
|---|---|---|
| App `.py` source files | 344 | yes |
| Registered agents | 41 | yes (doctor PASS) |
| Registered tools | 41 | yes (doctor PASS) |
| Tests collected | 1054 | yes |
| Tests passed / skipped / failed | 1050 / 1 / 0 | yes |
| OpenAPI operations | 94, unique IDs | yes |
| Python packages | 0 warnings | yes |
| `moon doctor` | 16 PASS / 0 WARN / 0 FAIL | yes |
| Ollama models available | 25 local | yes |
| Ready models (pre-pulled) | 4 | yes |

### 3.2 Incomplete / not-yet-verified
| Item | Status |
|---|---|
| Live browser HUD (`http://127.0.0.1:8777/ui`) | Not verified in this pass |
| Telegram bridge | Not verified in this pass |
| ACP bridge | Not verified in this pass |
| Cloud provider integrations | Configured; NOT deployed |
| Clean-wheel `pip install` | Verified by CI workflow |
| systemd units | Historically pointed at the removed `/home/meow/Projects/MOON` path; corrected in D-02 |
| Docker daemon startup | Validated by YAML parse + inspection only (no Docker daemon) |

### 3.3 Configuration audit
- `.env` exists with concrete values (MODEL, OLLAMA_BASE_URL, MOON_PORT, HERMES_PROVIDER,
  HERMES_MODEL, VOICE_PRESET). `.env.example` documents the schema.
- `docker-compose.yml` parses cleanly; CMD is `uvicorn app.terminal_interface:app --host 0.0.0.0 --port 8777`.
- `make test`, `make live`, `make run`, `make build`, `make serve` all verified.

### 3.4 Security posture
Auth is intentionally **off by default** for local single-user use. The token gate
is enabled by setting `MOON_TERMINAL_TOKEN` (legacy aliases accepted). Command-
execution surfaces are token-gated. No live credentials found in tracked text.
OpenAI-compatible endpoint is `http://127.0.0.1:11434/v1`.

### 3.5 Removed/historical (preserved)
- `deploy/` systemd units were corrected (D-02) to point at the real repository
  path; the old `/home/meow/Projects/MOON` path no longer exists and is not used.
- `MOON` (singular) at `/home/meow/Projects/MOON` is a historical artifact; the
  canonical project is `MOON-AI` at `/home/meow/Projects/MOON-AI`.

---

## 4. Key facts

| Item | Value |
|---|---|
| Version | 0.1.0 |
| Python | 3.14.10 |
| Runtime | `python -m moon` (CLI) |
| API server | FastAPI on `0.0.0.0:8777` (Docker) |
| Terminal REPL | WebSocket + REST |
| Frontend | Textual (terminal HUD) + CYCLONE (browser HUD) |
| Discovery | 344 app `.py`, 41 agents, 41 tools, 275 skills |
| Models | 25 local (Ollama) |
| Build | `make build` → wheel + sdist |
| CI | GitHub Actions (lint + test) |
| License | MIT |
| Homepage | `https://github.com/crsuvo100-gif/MOON-AI`

---

## 5. Post-P0/P1 verification snapshot (2026-12-03)

Recorded: 2026-12-03 (post-P0/P1). Authority: `PROJECT_STATUS.md` (state) and this
file (evidence). No source code was modified for this document.

### 1. Scope and method

- Read-only inspection of the working tree at `/home/meow/Projects/MOON-AI`.
- Ground truth: git history, module inventory, runtime probes, and the real
  `pytest` / rebuild outputs in `reports/`.
- Where a claim could not be checked from code or from a live probe, it is
  recorded as **unverified** rather than assumed healthy.

### 2. Verified state (measured, not asserted)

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

### 3. Findings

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

### 4. Risks (carried forward)

1. Editing the wrong tree of the duplicate (highest-probability wasted work).
2. Destructive cleanup or DB migration without backup.
3. "Works" claims that depend on Ollama/`qwen3:0.6b` or on localhost binding.
4. Agent orchestration regressions — keep changes one logical commit each.
5. Any cleanup that touches `data/executions.db` or `.ori/state.sqlite`.

## 6. Explicitly not verified here

Live browser HUD, Telegram/ACP bridges, cloud provider keys, clean-wheel install
from an empty venv, systemd units (historically pointed at the removed
`/home/meow/Projects/MOON` path), and the default model's real agent quality.

## 7. Gates

P0 is complete when this file plus `FEATURE_INVENTORY.md`,
`REQUIREMENTS_TRACEABILITY.md` and `NEXT_STEPS.md` exist and agree with each
other. P1 requires a fresh baseline table (see `TEST_REPORT.md`). No P2+
destructive or source-changing step runs before those gates are accepted.
