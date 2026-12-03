# MOON — Changelog

## [Unreleased]

### Final verification snapshot (2026-11-30)
- Added `docs/FINAL_VERIFICATION_2026_11_30.md`: 322/322 module imports,
  1053 passed / 2 skipped, CYCLONE 18 PASS, both CI workflows green at `b4c772f`.
- Corrected four stale `/home/meow/Projects/MOON/` path references to the
  current `MOON-AI` directory.

### CYCLONE version labels unified at 10.0.0 (verified)
- `server.js` startup/persona/listen log, `package.json` description and
  `config.js` no longer advertise stale `V8`/`V9`/`3.0.0` versions.
- Added a regression check in `apps/cyclone/test.js`; CYCLONE suite now 18 PASS.
- No behavior, API or architecture change; `pytest` = 1053 passed, 2 skipped.

### CYCLONE telemetry integrity (verified)
- Added `GET /api/metrics` to `apps/cyclone/server.js`: real process RSS/heap/CPU, system memory, load average, event-loop lag and uptime only.
- Replaced randomized browser telemetry with live `/api/metrics` samples, measured round-trip latency, real sparkline and explicit `—`/`OFFLINE` states.
- Added `metrics` terminal command; removed duplicate `health` command from the index.
- Removed fabricated static UI values; neutral ring/meters until real data arrives.
- Added regression tests: 17 PASS for CYCLONE (was 15). README and checkpoint updated.

### Added
- `moon agents status|list|gc`: read-only inspection of the agent factory store plus staging/approved/quarantine counts, and age-based archiving of old staging/quarantine agents (`--apply` required; archives to `<root>/.gc/<timestamp>/`)
- 50+ specialist agents across 8 categories (cyber, research, coding, security, voice, admin, creative, monitor)
- 120 tools across 3 tiers (core, professional, advanced)
- Three-layer memory system (conversation, workspace SQLite, semantic TF-IDF)
- Multi-agent swarm orchestration with 6 roles
- Plan-and-execute loop with 5 phases
- Full REST API (7 endpoints)
- TUI terminal interface with command palette
- Female voice TTS (espeak f5 + SoX timbre chain)
- Microphone dictation with Vosk
- ASCII art generation (pyfiglet, cowsay, boxes, unicode)
- Image generation (Pillow, matplotlib)
- QR code generation
- PDF tools (pypdf)
- OCR (pytesseract)
- Web research pipeline with curl fallback
- Knowledge graph / semantic memory
- Structured output tools (json_schema, xml_schema, yaml_schema, csv_schema)
- Task queue with priority scheduling
- Workflow DAG executor
- Decision matrix tool
- Chain tool (sequential tool chaining)
- Parallel tool execution
- Report generation (Markdown, HTML, PDF, JSON)
- Evaluation runner
- Resource inventory tool
- Subprocess execution tool
- HTTP multipart upload tool
- Random data generation tool
- Expression evaluation tool
- chain-of-thought reasoning tool
- 13 personas with intent routing
- RUNLEVEL-based capability gating
- Permission levels on all tools
- systemd user service with auto-start + self-heal
- Deep monitor (every 15 min) verifying real HTTP response
- One-command installer (install.sh + install_moon_full.py)
- Setup wizard for first-run configuration
- Ollama model integration (primary) + OpenAI fallback
- 130 tests (unit, integration, agent, tool, runtime, security, e2e)
- CI/CD via GitHub Actions (Python 3.11 + 3.13 matrix)
- Portable across Linux/macOS
- Comprehensive documentation (README, Installation, Configuration, Architecture, Usage, Development, Troubleshooting, Security)

### Changed
- Consolidated MOON to single canonical checkout at /home/meow/Projects/MOON
- All systemd units + launcher + desktop entry repointed to canonical path
- HUD owned by moon-hud.service; moon-monitor.timer only health-checks


### Fixed
- Packaging: console script `main:main` requires the project root on sys.path; added `[tool.setuptools] py-modules = ["main"]` so the editable install resolves it.
- Packaging: hard-required `torch`/`torchaudio`/`scipy`/`asyncpg`/`kokoro-onnx`/`langdetect` in requirements.txt broke clean installs and are optional features; moved them to requirements-optional.txt (graceful degraded mode).
- Dependency sync: pyproject.toml runtime extras aligned with requirements.txt.
- Installer: acceptance test fixture copied the full repo (127k files / ->120s); switched to a selective copy ignoring caches, venvs and version control.
- Memory: app/memory/cloud_store.py imported asyncpg at module top, which blocked `app.memory` import when asyncpg is absent; now lazy-guarded.

---

- Core agent engine with 13 personas
- 13 intent routing rules
- Tool-calling loop with observation and error recovery
- 120 tools across core/pro/advanced tiers
- 50+ specialist agents
- Three-layer memory system
- Multi-agent swarm
- Plan-and-execute loop
- REST API
- TUI terminal
- Voice TTS
- systemd service
- One-command installer
- 130 tests
- Full documentation
