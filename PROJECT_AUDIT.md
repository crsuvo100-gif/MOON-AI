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
