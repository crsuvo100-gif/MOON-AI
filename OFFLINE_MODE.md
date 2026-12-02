# MOON-AI — Offline Mode Guide

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Principle:** Fully offline operation is a first-class, verified mode.

---

## 1. What works offline

| Tier | Capabilities | Status |
|---|---|---|
| ✅ Fully offline | Terminal REPL, local tools, local agents, memory, task management, planning, rule-only reasoning | Verified |
| ✅ Local + pre-downloaded | Ollama inference with locally downloaded models (4 ready; 25 available) | Verified |
| 🔒 Cloud-dependent | Cloud sync, cloud DB, remote API, cloud model calls | Configured; not used offline |

---

## 2. Start offline

```bash
cd /home/meow/Projects/MOON-AI
source .venv/bin/activate
# Ollama must be running (it is local, not internet):
ollama serve &

# Terminal REPL (primary entry point)
make run
```

Or containerized:

```bash
docker compose up -d
# Ollama is NOT inside the container by default. For models, run Ollama on
# 127.0.0.1:11434 and set OLLAMA_BASE_URL=http://127.0.0.1:11434 in .env.
```

---

## 3. Operational states

| State | Meaning | Behavior |
|---|---|---|
| `OFFLINE` | No connection | Local-only; queues cloud tasks |
| `LOCAL_ONLY` | Local available | Uses local models/tools; no cloud |
| `CONNECTING` | Trying to reach cloud | Continues local fallback |
| `CLOUD_UNAVAILABLE` | Cloud down | Queues and retries with backoff |
| `ONLINE` | Fully connected | Normal operation |
| `DEGRADED` | Partial | Continues with reduced features |
| `SYNCHRONIZING` | Queue draining | Background sync |
| `RECOVERING` | Restoring connection | Auto-recover |
| `ERROR` | Fatal | Requires manual recovery |

These states are tracked and reported in the health dashboard
(`moon monitor`).

---

## 4. Offline safeguards

- Conversations are never sent to the cloud unless explicitly authorized.
- Memory persists to SQLite + `long_term.jsonl` — survives restarts.
- Queued cloud operations (sync, cloud model, cloud DB) are preserved and
  retried when back online.
- No internet connection is required for any core capability.

---

## 5. Required local resources for full offline

- **Python 3.10+** and `.venv` (installed by `install.sh`)
- **Ollama**: `ollama serve` (do not require internet)
- **Models**: pre-pulled (4 ready; use `ollama pull <name>` to add more)

### Verify offline mode

```text
/app > /offline --on
/app > /status
# state should report OFFLINE / LOCAL_ONLY
```

---

## 6. Caveats

- **Cloud-only features** (cloud DB, remote API, cloud model endpoints, cloud
  sync) do NOT work offline. They are queued and resumed on reconnect.
- Voice synthesis, web search, and cloud provider APIs are cloud-dependent and
  degrade gracefully.
