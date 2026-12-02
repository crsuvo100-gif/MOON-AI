# MOON-AI — Hybrid Mode Guide

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Principle:** One MOON identity across local and cloud; coordinated by the
Hybrid Intelligence Router.

---

## 1. Architecture

```
Local core (Kali)                    Cloud core (global)
┌──────────────────────┐            ┌──────────────────────┐
│ Ollama (local)       │            │ Vercel static + API  │
│ SQLite / memory      │            │ HTTPS + token gate   │
│ Tools / 41 agents    │◄──router──►│ Neon/Supabase (opt)  │
│ Offline + local apps │   state    │ Background jobs     │
└──────────────────────┘            └──────────────────────┘
```

- The router negotiates state, model selection, and agent selection.
- State flows: ONLINE / ONLINE_SYNCING / OFFLINE / LOCAL_ONLY /
  CLOUD_UNAVAILABLE / DEGRADED / SYNCHRONIZING / RECOVERING / ERROR.

---

## 2. State machine

| State | Meaning | Router behavior |
|---|---|---|
| `ONLINE` | Full connection | Normal routing |
| `SYNCHRONIZING` | Queue draining | In-flight sync without interrupting work |
| `OFFLINE` | No network | Local-only; queue cloud tasks |
| `LOCAL_ONLY` | Local available | Local models/tools; no cloud |
| `CLOUD_UNAVAILABLE` | Cloud down | Retry with backoff; queue |
| `DEGRADED` | Partial connectivity | Reduced but functional |
| `RECOVERING` | Restoring | Auto-recover; resume authorized tasks |
| `ERROR` | Fatal | Requires manual intervention |

---

## 3. Local-first sync rules (per spec)

- Persistent queues (SQLite + long-term records)
- Unique identifiers on every operation
- Idempotent operations (safe retries)
- Version tracking + conflict detection
- Conflict resolution: never silently overwrite newer data
- Retry with backoff
- Interrupted-transfer recovery
- Data-integrity validation
- Sync history + failure reporting
- CRDTs only where justified (not required for personal sync)

---

## 4. Usage

```bash
# start the local core
make run

# hybrid router is active automatically. Check state:
moon monitor --state

# sync status
moon sync status

# resume after disconnect
moon recover
```

---

## 5. Identity consistency

Both environments share the same application architecture, model registry, tool
registry, and memory schema. Models and agents are registered identically in
local and cloud configuration.
