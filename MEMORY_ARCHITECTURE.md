# MOON-AI — Memory Architecture

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Design:** Independent, user-owned memory.

---

## 1. Persistent memory

Memory lives in SQLite and a durable JSONL log:

| File | Purpose |
|---|---|
| `data/moon.db` | Structured memory records (agents, tasks, users) |
| `app/logs/long_term.jsonl` | Long-term conversation/learning records |

---

## 2. Memory types

| Type | Scope | Storage |
|---|---|---|
| Working memory | Current session | RAM + ephemeral |
| Conversation memory | Session + optional long-term | SQLite / JSONL |
| Long-term memory | Durable | SQLite / JSONL |
| User preference | Global | SQLite |
| Project memory | Per-project | SQLite |
| Task memory | Per-task | SQLite |
| Agent memory | Per-agent | SQLite |

---

## 3. Knowledge & retrieval

- Knowledge base + document indexing.
- Semantic retrieval with an offline deterministic fallback (no vector DB required).
- Memory governance (source, timestamp, classification, retention).
- Export/import and deletion controls via the Memory API.

---

## 4. Cloud sync (optional)

Long-term memory can be synchronized to the cloud (configured, not active).
Sync follows the Hybrid Router policy: only user-authorized data is synchronized.

---

## 5. Backup & restore

```bash
moon backup --dir ./backups
moon restore --from ./backups/<snapshot>
```

Backup + restore procedures are in `BACKUP_AND_RECOVERY.md`.
