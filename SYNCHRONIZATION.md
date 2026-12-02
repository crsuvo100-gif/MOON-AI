# MOON-AI — Hybrid Synchronization

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Design:** Local-first sync; CRDTs only where justified.

---

## 1. Core requirements (per spec)

- Persistent queues (SQLite + records in long-term JSONL)
- Unique identifiers on every operation
- Idempotent operations (safe retries)
- Version tracking
- Conflict detection
- Conflict resolution: NEVER silently overwrite newer data
- Retry with backoff
- Interrupted-transfer recovery
- Data-integrity validation
- Sync history
- Failure reporting

---

## 2. Sync policies

Configurable per sync domain (private/public):

| Option | Behavior |
|---|---|
| `allow` | Data syncs normally |
| `deny` | Blocked |
| `approve` | Requires user approval |

---

## 3. Status & recovery

```bash
moon sync status
moon sync resume
```

The router transitions through `SYNCHRONIZING`/`RECOVERING` automatically after a
disconnect and resumes authorized tasks. Full procedure in `SYNCHRONIZATION.md`.
