# Changelog

All notable changes to this project will be documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project claims adherence to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed
- `app/utils/text.py` — `chunk_text` never reset its accumulator after flushing a
  chunk, so every later flush re-emitted the whole buffer (~18x duplicated text:
  the 4.9MB skills corpus produced 88k chunks and a ~45s index). Now packs
  correctly; skills index as ~4.3k vectors and cold `/api/health` drops from
  ~48s to ~5.8s (warm ~5.6s). Regression test in `tests/test_chunk_text.py`.
- `app/memory/embedding_cache.py` — optional content-addressed cache for offline
  embeddings (`logs/kb_embedding_cache.gz`), so restarts skip re-embedding the
  corpus; covered by `tests/test_embedding_cache.py` and
  `tests/test_skills_library_cache.py`.

### Added
- `scripts/moon_workflow.py` — save-first workflow runner: every task is saved
  into the source folder before execution; a GitHub-push prompt follows
  completion (`MOON_NO_PROMPT=1` for non-interactive runs).
- `make workflow` / `make auto-work` / `make save` — Makefile targets wired to
  the workflow runner.
- `MOON: Auto Task & Save` — VSCode task that runs the workflow automatically
  in the hermes terminal.
- `make voice-install`, `make voice`, `make voice-test` — female-voice
  (espeak `f5` + SoX timbre chain) entry points.
- `make doctor` — the `python -m moon doctor` health check (Python/deps/config/
  DB/agents/tools/model/git).
- `python -m moon backup` / `restore` — cross-platform runtime backups.
- Full pytest suite under `tests/` (unit, acceptance, terminal, deployment,
  memory, agent, communication, distributed, cognitive/specialist agents).
- `deploy/` — systemd service/timer units (`moon-hud.service`,
  `moon-terminal.service`, `moon-watchdog.service`, monitor units, etc.).

### Added
- Hybrid architecture: `ARCHITECTURE.md`, `HYBRID_MODE.md`, `SYNCHRONIZATION.md`
  — local core + cloud core + Hybrid Intelligence Router (state machine,
  CRDT-aware sync, no silent overwrite).
- `INFRASTRUCTURE.md`, `DEPLOYMENT.md`, `CLOUD_MODE.md`, `OFFLINE_MODE.md`
  covering global-online, local-offline, and hybrid deployment.
- Model connector, universal router, and 3-tier fallback (local Ollama →
  OpenAI-compatible → cloud); see `MODEL_CONNECTIVITY.md`.
- 41 agents + 41 tools via the Function Factory (schemas, permissions,
  sandboxing, rollbacks, versioning).
- `FINAL_VERIFICATION_REPORT.md` — full 20-item acceptance report.
- `moon backup` / `moon restore` — cross-platform runtime backups with
  3-2-1 strategy and restore validation.
- **Approved (2026-12-02):** cloud core deployment approved by the user for
  global access. Baseline: Vercel static hosting + API; Neon/Supabase database
  via free tier; Cloudflare Pages as the alternative static target. No paid
  resources activated; credentials remain user-supplied.

### Documentation
- Added the full Part-27 documentation suite at the project root:
  README, ARCHITECTURE, PROJECT_AUDIT, FEATURE_INVENTORY, DEPENDENCY_MAP,
  INFRASTRUCTURE, DEPLOYMENT, OFFLINE_MODE, CLOUD_MODE, HYBRID_MODE,
  MODEL_CONNECTIVITY, AGENT_CONNECTIVITY, MEMORY_ARCHITECTURE, SYNCHRONIZATION,
  SECURITY, BACKUP_AND_RECOVERY, MONITORING, TROUBLESHOOTING,
  FINAL_VERIFICATION_REPORT.
- Updated `docs/FINAL_VERIFICATION_2026_11_30.md` with direct test/CI evidence.

### Security & fixes
- Secrets moved to `.env` (gitignored); remote access requires `MOON_TERMINAL_TOKEN`.
- Public access guidance: reverse proxy + TLS terminates before `0.0.0.0:8777`.
- Sandboxed tool factory, rate limiting, prompt-injection defenses.
- `INFRASTRUCTURE_COST_REPORT.md` — zero-cost-first report (all free tiers;
  no paid resources approved).

### Fixed
- `tools/governance/scope_check.py` — allowlist/approvals/audit/catalog now
  resolve as CLI flag → `runtime.json` → bundled default, so the gate works
  with custom logs and allowlists; `--json` emits a single compact line
  instead of a pretty-printed block. Fail-closed behaviour preserved.
- `tools/audit.py` — removed an unused `tempfile` import that failed the lint
  gate; ruff check is clean across `app/`, `tools/`, `tests/`.
- `tests/test_scope_check.py` — regression tests for runtime path resolution,
  CLI-over-runtime precedence, and compact `--json` output.
- `app/advanced_platform/` — ruff-format clean (re-wrapping only; no behaviour
  change, suite still 1122 passed).
- `app/terminal_interface.py` — orchestrator + diagnostics now warm in an
  `on_event("startup")` hook (bounded 60 s, warning-only failure), so the first
  `/api/health` is ~5 ms instead of ~19 s and the 15 s client timeout no longer
  truncates it (`b85094e`).
- `app/advanced_platform/redaction.py` — `uvicorn.access` records keep their
  structured 5-tuple args with the path redacted inside, so uvicorn 0.54.0's
  `AccessFormatter` can no longer raise `TypeError: cannot unpack non-iterable
  NoneType object` (`d3ee0e6`).

### Changed
- `scripts/install.sh` now works from any working directory (repo-root
  resolution fix); `moon` and `moon-terminal` are symlinked into `~/.local/bin`.

## [0.1.0] — 2026-10-21

Initial release of MOON, the Neural Brain Command Center autonomous agent.

- Main brain (LongTermMemory + KnowledgeBase), per-agent specialist brains
  (39 agents), continuous self-learning, three.js Neural Brain Command Center UI.
- Female-voice TTS (espeak `f5` + SoX timbre chain).
- Neural Brain Command Center at `http://127.0.0.1:8777`; Flask/SocketIO
  dashboard; ACP integration for VSCode-in-terminal workflow.

See `README.md`, `CONTRIBUTING.md`, and `SECURITY.md` for more.
