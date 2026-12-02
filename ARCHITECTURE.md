# MOON-AI — Architecture

**Project:** MOON-AI (v0.1.0) — Independent Universal AI Assistant Ecosystem
**Branch:** `main` · **Commit:** `a0e2813` "build(complete): MOON-AI build project saved to repo"
**Canonical root:** `/home/meow/Projects/MOON-AI`
**Python:** 3.14.10 (.venv)
**Verified test result:** 1050 passed, 1 skipped, 0 failed, exit 0
**Doctor:** 16 PASS / 0 WARN / 0 FAIL, RESULT: PASS

---

## 1. Purpose

MOON is a self-hosted, autonomous AI assistant with a **connected terminal REPL**
and an optional browser HUD at `http://127.0.0.1:8777/ui`. It is a **Python-first**
application: the orchestrator, agents, tools, memory, model layer, services, and
terminal/UI are all Python, running on any platform with a compatible Python.
Shell scripts (`install.sh`, `start.sh`, `scripts/*.sh`, `Makefile`) are optional
bootstrap wrappers only — the real application is always launched through
`python -m moon`.

MOON's design contract (from the master specification):

- **Independent** — operates without Hermes, without a cloud provider, without a
  single AI provider, and without an internet connection.
- **Universal** — model-independent; OpenAI-compatible local/cloud endpoints.
- **Hybrid** — concurrent local (Kali) core + global cloud core, coordinated by an
  intelligence router.
- **Zero-cost-first** — open-source software, free tiers, local compute, self-hosting.

---

## 2. Two-Coordinate Operating Environment

```
┌─────────────────────────────────────────────────────────────┐
│                    HERMES (optional developer agent)         │
│         Optional autonomous developer agent; NOT required.   │
└───────────────────────────┬──────────────────────────────────┘
                            │ documented interfaces only
┌───────────────────────────┴──────────────────────────┐
│              MOON — ONE UNIFIED IDENTITY             │
│  ┌──────────────────┐    ┌──────────────────────────┐   │
│  │   LOCAL CORE     │    │   CLOUD CORE             │   │
│  │  (Kali/Linux)    │    │  (Public, HTTPS, global) │   │
│  │ • local inference│    │ • public web app         │   │
│  │ • local DB       │    │ • secure remote APIs     │   │
│  │ • local memory   │    │ • auth + remote access   │   │
│  │ • local tools    │    │ • cloud sync/monitoring  │   │
│  │ • local agents   │    │ • deployment management  │   │
│  │ • offline tasks  │    │ • background jobs        │   │
│  └──────────────────┘    └──────────────────────────┘   │
└───────────────────────┬───────────────────────────────┘
                        │
            ┌───────────▼───────────┐
            │ HYBRID INTELLIGENCE   │
            │ ROUTER                │
            │ • task routing        │
            │ • model selection     │
            │ • service availability│
            │ • agent selection     │
            │ • delegation          │
            │ • sync / failover     │
            └───────────────────────┘
```

Both environments maintain **one MOON identity** and the same application
architecture. The hybrid router is the only component that needs cloud-specific
configuration; every other module is environment-agnostic.

---

## 3. Local Core (Offline-Independent)

The local core runs on the user's Kali Linux machine. It is the **source of
truth for local data** and the default execution environment.

### 3.1 Local inference
- **Ollama** at `http://127.0.0.1:11434` (OpenAI-compatible `/v1` endpoint).
- 25 models available locally (CPU- and GPU-friendly), including
  `qwen3:0.6b`, `qwen3:8b`, `deepseek-r1:1.5b`, `deepseek-r1:8b`,
  `qwen3.5:4b/9b`, `nemotron-3.5-bolt` (e4b = 4-bit, bolt=fast).
- **Model router** selects by task type, hardware, privacy, cost, and latency.
  3-tier fallback: local Ollama → OpenAI-compatible → OpenRouter/HuggingFace.

### 3.2 Local database & storage
- **SQLite** (`data/`): agents, tools, tasks, memory records, config, logs.
- **Long-term memory JSONL** (`app/logs/long_term.jsonl`): durable, append-only
  conversation/learning records.
- **Semantic search** via deterministic offline embedding fallback (384-dim),
  no external vector DB required.

### 3.3 Local tools & agents
- 41 registered tools (browser, file manager, system commands, GitHub, MCP
  adapters, etc.) executed under a sandboxed, permission-gated Function Factory.
- 41 registered agents with isolated per-agent memory, each owned by MOON.

### 3.4 Offline operation
- All local features work without internet. The app degrades to `OFFLINE` /
  `LOCAL_ONLY` / `CLOUD_UNAVAILABLE` state, queues cloud-dependent operations,
  and preserves everything in SQLite.

---

## 4. Cloud Core (Global-Ready)

The cloud core runs independently of the user's machine. It is **not required** to
run MOON (nothing runs in cloud by default), but it exists so the platform can be
accessed globally and remain available when the local machine is off.

### 4.1 Components
- **Public web interface** — combined HTML/JS frontend served statically.
- **FastAPI backend** (`app.terminal_interface:app` on `0.0.0.0:8777` in Docker).
- **OpenAPI surface** — 94 operations, 94 unique operation IDs, 0 duplicates.
- **Authentication** — token gate (`MOON_TERMINAL_TOKEN`, with legacy alias
  support). Off by default for local; enabled for public.
- **Database** — SQLite locally; optional cloud relational DB (Neon/Supabase)
  via the provider abstraction. Not activated by default.
- **Deployment** — GitHub Actions CI (lint + test), Docker, Docker Compose, and
  Vercel static hosting config as available free-tier targets.

### 4.2 Health & monitoring
- `/api/health` (liveness + readiness).
- Token-gated command surfaces; rate limiting; request logging.
- Heartbeat/timer units (`moon-monitor.timer`) for background tasks.

---

## 5. Hybrid Intelligence Router

The router is the coordination layer. Responsibilities (per spec):

1. **Task routing** — local vs cloud vs hybrid dispatch.
2. **Model selection** — intelligent routing across providers with fallback.
3. **Service availability detection** — checks Ollama, cloud APIs, database,
   agents, and tools before use.
4. **Agent selection** — picks the right agent(s) for the task.
5. **Task delegation** — delegates to local or cloud agents.
6. **Synchronization** — CRDT-light, idempotent, version-tracked sync (see
   `SYNCHRONIZATION.md`).
7. **Failover & recovery** — per spec, offline queues, reconnect restore.

The router is **environment-agnostic**: it calls a stable adapter interface, so
the same routing logic serves the local machine and the cloud.

---

## 6. Other Major Subsystems

| Subsystem | Key modules | Notes |
|---|---|---|
| Intelligence / reasoning | `app/brain/*` | Orchestrator, intent detector, agent/tool model managers, safety validator, recovery policy, plan/goal lifecycle |
| Agent system | `app/agents/*`, `agent_factory/*` | 41 agents, lifecycle, health, capability analysis, evaluator, rollback, tester |
| Memory & knowledge | `app/memory/*` | Working/LTM/LTM+ / episodic / semantic; governance; retrieval; sync; backup |
| Tools / Function Factory | `app/tools/*`, `app/capability/*` | Registry, sandboxing, permission, verification, marketplace, tool acquisition |
| Planning & workflows | `app/orchestrator/*`, `app/runtime/*` | DAG planner, planner validator, checkpoint, cancellation, transaction |
| Model abstraction | `app/services/llm_service.py`, `app/config/model_config.py` | OpenAI-compatible provider adapter, multi-model routing |
| Agent connectivity | `app/connector/*` | Universal agent connector, ACP, cyclone router, hub, manifest, permissions |
| Security | `app/security/*`, `app/connector/permission.py` | Authorization, policy decision, DLP, prompt-injection firewall, sandbox, audit |
| Observability | `app/v13/observability.py`, `app/runtime/rate_limit.py` | Logs/metrics/traces/events, rate limiting |
| Backup & recovery | `app/runtime/backup.py`, `app/memory/backup.py` | 3-2-1 style snapshots, restore, integrity validation |

---

## 7. Layered Independence

MOON is layered so that no single dependency is mandatory at runtime:

```
Layer 5  (UI: WebSocket terminal, HTTP API, browser HUD)
Layer 4  (Agent system + Universal Agent Connector)
Layer 3  (Tool / Function Factory + Agent sandboxing)
Layer 2  (Memory + Knowledge + Database)
Layer 1  (Reasoning / Planning / Orchestration)  ← MOON's "brain"
Layer 0  (Model abstraction + Provider adapters) ← models are OPTIONAL
```

**Models are optional intelligence providers.** The reasoning layer, orchestrator,
memory, and tools do not require a model at all; they degrade gracefully when no
model is reachable.

---

## 8. Independence Guarantees (what MOON does NOT permanently depend on)

MOON must not permanently depend on any of:

- HERMES (optional developer agent — only via documented interfaces).
- Any individual AI model or provider (OpenAI, OpenRouter, HuggingFace all optional).
- Any external agent (only via the universal connector, which MOON orchestrates).
- Any cloud provider (cloud is optional; the local core is fully self-contained).
- Any specific database (SQLite default; provider abstraction supports others).
- Any internet connection (fully offline operation is a first-class mode).

This is enforced architecturally: the model layer, cloud layer, and cloud
database are all optional, and `moon doctor` reports their availability as
PASS/WARN/FAIL rather than hard dependencies.
