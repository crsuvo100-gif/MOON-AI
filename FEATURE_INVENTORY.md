# FEATURE_INVENTORY.md — what MOON-AI actually ships

One row per user-facing capability. Status is evidence-based at the time of
writing; "unverified" means the code path exists but no live check was run here.

Legend: **Full** = implemented and exercised · **Partial** = implemented, some
documented behaviour not wired/tested · **Gap** = documented intent, no wired
path · **Unverified** = exists, needs a live check.

## CLI and runtime

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| `moon terminal` REPL | `moon/`, `main.py` | Full | rebuild smoke checks; documented `make run` |
| HTTP API + browser HUD on `:8777` | `app/api/interface.py`, `app/terminal_interface.py` | Full | `/api/health` → 200 live |
| `make serve` / `serve-web` | `Makefile:65,69` | Full | targets present; launch details in `docs/DEPLOY.md` |
| Rebuild pipeline (venv → install → compile → pytest → smoke → extensions) | `scripts/rebuild.sh`, `Makefile:188` | Full | last run `REBUILD OK`, 21/21, 15/15 |
| `make check-extensions` / editor integration | `.vscode/extensions.json`, tasks | Full | 15/15 core extensions |
| `make verify-full` | `Makefile:147` | Full | depends on compile + suite |
| `make release` / `pipeline` | `Makefile:200,207` | Partial | runs rebuild; publishing needs explicit approval |

## Agents and orchestration

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| Specialist agent runtime | `app/agents/` (48 modules, 4 subdirs) | Full | `app/agents/base.py`, `base_runtime.py` |
| Agent factory (staging/approved/quarantine) | `app/agent_factory/` | Full | `cli.py` `status`/`list`/`gc`; 430 staging entries |
| Agent maintenance CLI (factory) | `app/agent_factory/cli.py` | Full (added this pass) | `tests/unit/test_agent_factory_cli.py` |
| Connected-agent task submission with permission gating | `app/agents/communication_protocol.py`, API | Full (per design) | gating enforced in code; E2E run not performed here |
| Agent memory (per-agent isolated) | `app/agents/*memory*`, `app/memory/` | Partial | storage layer exists; isolation not measured |
| Auto-learning / evaluation loop | `app/learning/`, `app/evaluation/` | Partial | modules present; no quality gate measured |
| 39 specialists (README claim) | README vs `app/agents` | Unverified | count differs from a naive module count; clarify the definition before repeating the number |

## Memory, knowledge, brain

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| Brain/knowledge store | `app/brain/`, `app/knowledge/` | Full (per design) | not exercised live in this pass |
| Health/diagnostics endpoints | `app/api/gateway.py:65`, `app/terminal_interface.py:941` | Full | `/api/health` full diagnostics |
| SQLite persistence | `data/executions.db`, `.ori/state.sqlite` | Partial | works; no versioning or backup (F-04) |

## Interfaces and integrations

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| Voice input/output | `app/voice.py`, `app/voice_engine.py` | Gap | documented as not wired; no CLI/Makefile path |
| GitHub integration | connector layer | Unverified | needs a configured token/repo; not attempted (secrets) |
| Telegram bridge | `app/connector/` | Unverified | no live check |
| ACP bridge to the editor | `.vscode/extensions.json`, `automaitiq.hermes-agent` | Unverified | extension active in the running window |
| Cloud providers | `.env.example`, `docs/DEPLOY.md` | Unverified | requires user credentials |

## Security and operations

| Capability | Where | Status | Evidence / note |
| --- | --- | --- | --- |
| Terminal token gate (default off) | `app/terminal_interface.py:196` | Full | documented; aliases accepted |
| Public paths (`/api/health`, `/health`, docs) | `app/terminal_interface.py:199` | Full | intentional |
| CORS default | `127.0.0.1:8777` | Full | documented |
| Secret scanning / dependency audit | — | Missing | not run; see `NEXT_STEPS.md` S-05 |
| Structured logging policy | `app/logs/` | Unverified | no policy document found |

## Deliberately excluded from "verified"

Anything that needs a paid/cloud credential, a physical microphone, or a live
third-party service is listed as unverified or gap — not as a pass.