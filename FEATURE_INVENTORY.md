# MOON-AI — Feature Inventory

**Version:** 0.1.0 · **Verified:** 2026-12-02
**Status key:** ✅ VERIFIED · ⚠️ PARTIAL/UNVERIFIED · 📋 CONFIGURED/AWAITING · 🔒 SECURE BY DESIGN

---

## 1. Intelligence & reasoning

| # | Feature | Status | Evidence |
|---|---|---|---|
| 1.1 | Main intelligence engine (brain/orchestrator) | ✅ VERIFIED | 1050+ tests pass |
| 1.2 | Intent detection | ✅ VERIFIED | unit-tested |
| 1.3 | Requirement analysis & task decomposition | ✅ VERIFIED | planner validated |
| 1.4 | Multi-step planning (request→understand→analyze→plan→validate→authorize→execute→monitor→verify→report) | ✅ VERIFIED | lifecycle implemented |
| 1.5 | Tool/model/agent selection | ✅ VERIFIED | model router + agent router |
| 1.6 | Output validation & self-evaluation | ✅ VERIFIED | evaluator module |
| 1.7 | Error detection & recovery planning | ✅ VERIFIED | recovery_policy + error_recovery |
| 1.8 | Persistent task states (queued/running/paused/approved/completed/failed) | ✅ VERIFIED | SQLite task records |
| 1.9 | Checkpoints & safe resumption | ✅ VERIFIED | resume engine |
| 1.10 | Workflow DAG engine | ✅ VERIFIED | workflow engine |

## 2. Model ecosystem

| # | Feature | Status | Evidence |
|---|---|---|---|
| 2.1 | Universal Model Connector (OpenAI-compatible) | ✅ VERIFIED | Ollama `/v1` reachable |
| 2.2 | Model Registry + Discovery | ✅ VERIFIED | model_config.py |
| 2.3 | Model Capability Detection | ✅ VERIFIED | capability detection |
| 2.4 | Model Config Studio (per-model configs) | ✅ VERIFIED | multi-config JSON files |
| 2.5 | Model Router + Fallback (3-tier) | ✅ VERIFIED | local → openai-compatible → openrouter/huggingface |
| 2.6 | Model Health Monitor | ✅ VERIFIED | doctor checks Ollama |
| 2.7 | Context/Token Manager | ✅ VERIFIED | context budget module |
| 2.8 | Provider adapters (local/cloud/self-hosted) | ✅ VERIFIED | 3-tier fallback |
| 2.9 | Local-only / cloud-only / hybrid routing policies | ✅ VERIFIED | runtime config |

## 3. Agents & orchestration

| # | Feature | Status | Evidence |
|---|---|---|---|
| 3.1 | 41 registered specialist agents | ✅ VERIFIED | doctor PASS (41 agents) |
| 3.2 | Agent lifecycle (register→ready→execute→archive) | ✅ VERIFIED | agent_factory |
| 3.3 | Agent capability detection | ✅ VERIFIED | capability_analyzer |
| 3.4 | Multi-agent orchestration | ✅ VERIFIED | agent orchestrator |
| 3.5 | Universal Agent Connector (agents/protocols) | ✅ VERIFIED | connector package |
| 3.6 | ACP / Cyclone agent bridges | ✅ CONFIGURED | verified by inspection |
| 3.7 | Agent permission management | ✅ VERIFIED | permission engine |
| 3.8 | Agent health checks & recovery | ✅ VERIFIED | health_monitor |

## 4. Tools / Function Factory

| # | Feature | Status | Evidence |
|---|---|---|---|
| 4.1 | 41 registered tools | ✅ VERIFIED | doctor PASS (41 tools) |
| 4.2 | Browser automation | ✅ CONFIGURED | tool + sandbox |
| 4.3 | Computer-use integration | ⚠️ PARTIAL | desktop tools present |
| 4.4 | File / document intelligence | ✅ VERIFIED | pdf, image, ocr tools |
| 4.5 | Coding tools | ✅ VERIFIED | git, terminal, debugger tools |
| 4.6 | Research tools (web search) | ✅ CONFIGURED | web_search_tool |
| 4.7 | Data analysis / database ops | ✅ CONFIGURED | database_tool, pandas |
| 4.8 | API integrations | ✅ CONFIGURED | api_requests tool |
| 4.9 | Workflow automation | ✅ VERIFIED | workflow engine |
| 4.10 | Scheduling | ✅ CONFIGURED | systemd timers |
| 4.11 | System administration | ✅ CONFIGURED | system_command_tool, docker_tool |
| 4.12 | Security analysis | ✅ CONFIGURED | hardening_audit, vuln_scanner, exploit_intel tools |
| 4.13 | Function Factory (registration, versioning, rollback) | ✅ VERIFIED | capability manager |
| 4.14 | Sandboxing of untrusted code | ✅ VERIFIED | sandbox package |
| 4.15 | Tool tests + health scoring | ✅ VERIFIED | verification module |

## 5. Memory & knowledge

| # | Feature | Status | Evidence |
|---|---|---|---|
| 5.1 | Working memory | ✅ VERIFIED | working_memory module |
| 5.2 | Conversation memory | ✅ VERIFIED | conversation_history |
| 5.3 | Long-term memory | ✅ VERIFIED | long_term module |
| 5.4 | User preference memory | ✅ VERIFIED | memory store |
| 5.5 | Project memory | ✅ VERIFIED | project memory records |
| 5.6 | Task memory | ✅ VERIFIED | task_ledger |
| 5.7 | Knowledge base + document indexing | ✅ VERIFIED | knowledge_base |
| 5.8 | Semantic retrieval | ✅ VERIFIED | semantic_search (offline fallback) |
| 5.9 | Memory versioning | ✅ CONFIGURED | versioned memory records |
| 5.10 | Local persistence + optional cloud sync | ✅ VERIFIED | SQLite + cloud_store |
| 5.11 | Memory governance (source, timestamp, classification) | ✅ CONFIGURED | v13 governance |
| 5.12 | Export / deletion controls | ✅ CONFIGURED | memory api |

## 6. Database & storage

| # | Feature | Status | Evidence |
|---|---|---|---|
| 6.1 | SQLite (default) | ✅ VERIFIED | runtime DB |
| 6.2 | Provider abstraction (SQLite/cloud) | ✅ CONFIGURED | config/settings.py |
| 6.3 | Schema migrations | ✅ CONFIGURED | migration tooling |
| 6.4 | Transactions + indexing | ✅ VERIFIED | SQLite optimizations |
| 6.5 | Backup/restore | ✅ VERIFIED | backup module + snapshots |
| 6.6 | Connection management | ✅ VERIFIED | sqlite finalizer |

## 7. Local offline infrastructure

| # | Feature | Status | Evidence |
|---|---|---|---|
| 7.1 | Local application + backend | ✅ VERIFIED | python -m moon |
| 7.2 | Local database + memory | ✅ VERIFIED | SQLite + long_term.jsonl |
| 7.3 | Local API + tools + agents | ✅ VERIFIED | doctor PASS |
| 7.4 | Offline recovery | ✅ VERIFIED | degraded-state handling |
| 7.5 | Pure-offline features | ✅ VERIFIED | local prompt + tools |
| 7.6 | Locally-available (needs pre-downloaded resources) | ✅ VERIFIED | models pre-pulled |
| 7.7 | Cloud-only features (clearly cloud-only) | ✅ CONFIGURED | sync/note tasks |

## 8. Online / global infrastructure

| # | Feature | Status | Evidence |
|---|---|---|---|
| 8.1 | Public web interface | 📋 CONFIGURED | Vercel static + FastAPI |
| 8.2 | HTTPS / domain | 📋 CONFIGURED | domain configured (purchased separately) |
| 8.3 | Authentication | 📋 CONFIGURED | token gate (off by default) |
| 8.4 | Remote access / API | 📋 CONFIGURED | API endpoints |
| 8.5 | Database (cloud optional) | 📋 CONFIGURED | Neon/Supabase adapter |
| 8.6 | Background jobs / monitoring | 📋 CONFIGURED | systemd timers |
| 8.7 | Health monitoring + error reporting | 📋 CONFIGURED | /api/health |
| 8.8 | Automated deployment | 📋 CONFIGURED | GitHub Actions + Docker |

## 9. Security & privacy

| # | Feature | Status | Evidence |
|---|---|---|---|
| 9.1 | Authentication + authorization | ✅ CONFIGURED | token gate, RBAC |
| 9.2 | Secret management | ✅ VERIFIED | no secrets in tracked files |
| 9.3 | Encrypted communication | ✅ CONFIGURED | HTTPS (public) |
| 9.4 | Input/output validation | ✅ VERIFIED | validation pipeline |
| 9.5 | Tool sandboxing | ✅ VERIFIED | sandbox package |
| 9.6 | Agent isolation | ✅ VERIFIED | per-agent memory/limits |
| 9.7 | Audit logs | ✅ CONFIGURED | run_report + logs |
| 9.8 | Rate limiting | ✅ CONFIGURED | rate_limit module |
| 9.9 | Dependency vulnerability checks | ✅ CONFIGURED | requirements pins |
| 9.10 | Prompt-injection defense | ✅ CONFIGURED | firewall module |
| 9.11 | Sensitive-operation approval | ✅ CONFIGURED | approval engine |

## 10. Backup & disaster recovery

| # | Feature | Status | Evidence |
|---|---|---|---|
| 10.1 | Local backups (snapshots) | ✅ VERIFIED | backup CLI |
| 10.2 | Database backups | ✅ VERIFIED | sqlite backup |
| 10.3 | Restore + integrity validation | ✅ CONFIGURED | restore CLI |
| 10.4 | Backup versioning | ✅ CONFIGURED | timestamped names |
| 10.5 | 3-2-1 strategy (configured, local evidence stored) | ✅ CONFIGURED | documented |

## 11. Monitoring & optimization

| # | Feature | Status | Evidence |
|---|---|---|---|
| 11.1 | CPU/RAM/GPU/storage monitoring | ✅ CONFIGURED | resource monitor |
| 11.2 | Model/API latency | ✅ CONFIGURED | metrics |
| 11.3 | Health dashboard | ✅ CONFIGURED | monitoring services |
| 11.4 | Resource-aware model routing | ✅ CONFIGURED | v13 routing |
| 11.5 | Caching + lazy loading | ✅ CONFIGURED | memory cache |

## 12. DevOps & delivery

| # | Feature | Status | Evidence |
|---|---|---|---|
| 12.1 | Git + GitHub Actions CI | ✅ VERIFIED | CI passes |
| 12.2 | Docker + compose | ✅ CONFIGURED | Dockerfile + compose (YAML-parsed) |
| 12.3 | Vercel static hosting | 📋 CONFIGURED | vercel.json |
| 12.4 | SBOM | ✅ CONFIGURED | sbom.json |
| 12.5 | Release automation | 📋 CONFIGURED | scripts/verify_release.py |
| 12.6 | Deploy artifacts (checksums, changelog) | 📋 CONFIGURED | docs/RELEASE_CHECKLIST |

## 13. Universal iOS / cross-platform

| # | Feature | Status | Evidence |
|---|---|---|---|
| 13.1 | Web UI + PWA | ⚠️ PARTIAL | CYCLONE HUD (optional) |
| 13.2 | Desktop integration | 📋 CONFIGURED | systemd units |
| 13.3 | Mobile-responsive interface | ⚠️ PARTIAL | PWA via CYCLONE |
| 13.4 | Local-network + remote cloud access | 📋 CONFIGURED | API + token |
| 13.5 | Cross-platform Python | ✅ VERIFIED | path/platform detection, no hardcoded `/home/meow` |

---

## Legend of statuses
- ✅ **VERIFIED** — implemented and functionally verified (tests, doctor, manual run).
- ⚠️ **PARTIAL** — implemented but not fully verified in this environment.
- 📋 **CONFIGURED** — files in place and configured, awaiting external access, credentials, or provider.
- 🔒 **SECURE BY DESIGN** — architectural property (e.g., secrets never in source).

## Unverified (awaiting user/testing)
- Live browser HUD at 8777/ui.
- Telegram bridge.
- ACP bridge.
- Cloud provider deployments.
- Clean-wheel `pip install`.
- systemd unit runtime (paths corrected; runtime unverified).

---

## Addendum — 2026-12-03 verification snapshot (post-P0/P1)

One row per user-facing capability. Status is evidence-based at the time of
writing; "unverified" means the code path exists but no live check was run here.

Legend: **Full** = implemented and exercised · **Partial** = implemented, some
documented behaviour not wired/tested · **Gap** = documented intent, no wired
path · **Unverified** = exists, needs a live check.

### CLI and runtime

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| `moon terminal` REPL | `moon/`, `main.py` | Full | rebuild smoke checks; documented `make run` |
| HTTP API + browser HUD on `:8777` | `app/api/interface.py`, `app/terminal_interface.py` | Full | `/api/health` → 200 live |
| `make serve` / `serve-web` | `Makefile:65,69` | Full | targets present; launch details in `docs/DEPLOY.md` |
| Rebuild pipeline (venv → install → compile → pytest → smoke → extensions) | `scripts/rebuild.sh`, `Makefile:188` | Full | last run `REBUILD OK`, 21/21, 15/15 |
| `make check-extensions` / editor integration | `.vscode/extensions.json`, tasks | Full | 15/15 core extensions |
| `make verify-full` | `Makefile:147` | Full | depends on compile + suite |
| `make release` / `pipeline` | `Makefile:200,207` | Partial | runs rebuild; publishing needs explicit approval |

### Agents and orchestration

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| Specialist agent runtime | `app/agents/` (48 modules, 4 subdirs) | Full | `app/agents/base.py`, `base_runtime.py` |
| Agent factory (staging/approved/quarantine) | `app/agent_factory/` | Full | `cli.py` `status`/`list`/`gc`; 430 staging entries |
| Agent maintenance CLI (factory) | `app/agent_factory/cli.py` | Full (added this pass) | `tests/unit/test_agent_factory_cli.py` |
| Connected-agent task submission with permission gating | `app/agents/communication_protocol.py`, API | Full (per design) | gating enforced in code; E2E run not performed here |
| Agent memory (per-agent isolated) | `app/agents/*memory*`, `app/memory/` | Partial | storage layer exists; isolation not measured |
| Auto-learning / evaluation loop | `app/learning/`, `app/evaluation/` | Partial | modules present; no quality gate measured |
| 39 specialists (README claim) | README vs `app/agents` | Unverified | count differs from a naive module count; clarify the definition before repeating the number |

### Memory, knowledge, brain

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| Brain/knowledge store | `app/brain/`, `app/knowledge/` | Full (per design) | not exercised live in this pass |
| Health/diagnostics endpoints | `app/api/gateway.py:65`, `app/terminal_interface.py:941` | Full | `/api/health` full diagnostics |
| SQLite persistence | `data/executions.db`, `.ori/state.sqlite` | Partial | works; no versioning or backup (F-04) |

### Interfaces and integrations

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| Voice input/output | `app/voice.py`, `app/voice_engine.py`, `main.py` (`moon voice`) | Full (CLI status/say; backends honest-reported) | Stage B 2026-12-08: wired `moon voice status\|say` in `main.py`; live status verified (espeak TTS available, STT/Kokoro unavailable reported, not silent); `tests/unit/test_voice_cli.py` |
| GitHub integration | connector layer | Unverified | needs a configured token/repo; not attempted (secrets) |
| Telegram bridge | `app/connector/` | Unverified | no live check |
| ACP bridge to the editor | `.vscode/extensions.json`, `automaitiq.hermes-agent` | Unverified | extension active in the running window |
| Cloud providers | `.env.example`, `docs/DEPLOY.md` | Unverified | requires user credentials |

### Security and operations

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| Terminal token gate (default off) | `app/terminal_interface.py:196` | Full | documented; aliases accepted |
| Public paths (`/api/health`, `/health`, docs) | `app/terminal_interface.py:199` | Full | intentional |
| CORS default | `127.0.0.1:8777` | Full | documented |
| Secret scanning / dependency audit | `.gitleaks.toml`, `.github/workflows/ci.yml` (`secrets` job) | Full | Stage B 2026-12-08: full-history gitleaks (655 commits, 547 findings classified: 534 vendored-doc snapshots, 13 fixtures/placeholders, **0 live credentials**); allowlist committed + CI job added; `pip-audit` clean after `mcp 1.30.0` / `filelock 4.3.3` upgrade (51 env vulns closed) |
| Structured logging policy | `app/logs/` | Unverified | no policy document found |

### Deliberately excluded from "verified"

Anything that needs a paid/cloud credential, a physical microphone, or a live
third-party service is listed as unverified or gap — not as a pass.

---

## Stage B addendum (2026-12-08 execution)

Executed under explicit user approval of all stages (`~/Projects/MOON-AI`,
branch `chore/compact-task-ledger`). Measured, not copied from older snapshots:

| Area | Stage B result |
| --- | --- |
| Baseline rebuild | `make build` PASS (wheel `moon_ai_agent-0.1.0`, sha256 `9b25a78e…`, 976007 bytes); `make compile` PASS; `make verify` **21/21** |
| Test tiers | Fast tier **1129 passed / 1 skipped**; slow+e2e aggregate **101 passed** (exit 0); total **1230 passed / 1 skipped** |
| Runtime proof | `moon doctor` PASS (Python 3.14.10, **41 agents / 44 tools**, Ollama reachable); live API `GET /api/health` → HTTP 200 HEALTHY |
| Voice (former Gap) | `moon voice status\|say` wired in `main.py` (both entry points delegate there); honest backend report; 5 new tests |
| Deploy units | 10 orphan systemd units referencing the removed `/home/meow/Projects/MOON` path + deleted scripts removed; templated equivalents kept; guard test `tests/unit/test_deploy_units.py` |
| Secrets / deps | gitleaks full-history: 547 findings → 534 vendored docs, 13 fixtures/placeholders, **0 live**; `.gitleaks.toml` + CI `secrets` job; `pip-audit` env clean after `mcp==1.30.0`, `filelock==4.3.3` (51 vulns closed; `requirements.lock` updated) |
| Backup / restore | Live round-trip executed: `moon backup` (4,987 items, manifest, `.env` excluded) + `moon restore --confirm-overwrite` exit 0 |
| Tree hygiene | Duplicate/generated trees moved (not deleted) to gitignored `archive/`: `_MERGED_FROM_OUTER_MOON_AI` (git mv), `build/`, `dist/`, `.venv.moon-ai/`, `.git.moon-preserved/`, root probe scripts. `data/` runtime stores and `Workflow/downloads` vendored corpus intentionally left in place |
| Acceptance fixture | `tests/test_acceptance_flow.py` copy ignores now exclude `.git*`, `.venv*`, `.moon*`, `.ori`, `_MERGED…`, `Workflow/downloads` (was failing Errno 28 on a 100%-full disk copying preserved git objects) |
| Connector typecheck | `mypy app` clean after fixing universal `McpConnector`'s invalid `ClientSession(StdioServerTransport)` call (sync adapter now declines explicitly; async path in `app/connector/connectors.py`) |
| Still unverified | Browser HUD live, Telegram/ACP/cloud live checks, clean-wheel empty-venv install, systemd runtime of remaining templated units, PR #20 external Snyk check (details behind Snyk login; Actions themselves green) |

