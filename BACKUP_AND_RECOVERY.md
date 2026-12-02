# MOON-AI — Backup & Disaster Recovery

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Design:** 3-2-1 backup strategy where resources permit.

---

## 1. Backup strategy

| Part of 3-2-1 | Implementation |
|---|---|
| 3 copies | Live data + 2 backup snapshots (local + optional cloud) |
| 2 media types | SQLite + long-term JSONL documents/files |
| 1 offsite | Optional encrypted cloud backup target |

---

## 2. What to back up

| Component | Backup source | Notes |
|---|---|---|
| Agents + tools | `data/agent_factory.db`, `data/tool_registry.db`, execution logs | Covered by `moon backup` |
| Knowledge base | `data/knowledge.db`, knowledge files | Covered by `moon backup` |
| Memory | `app/logs/long_term.jsonl` + SQLite memory | Covered by `moon backup` |
| Configuration | `.env` (secrets); config files | Manual + optional encrypted backup |
| Runtime data | `data/`, `logs/`, `backups/` | Covered by `moon backup` |

---

## 3. Backup commands

```bash
# Full snapshot (runtime + DB + logs)
moon backup --dir ./backups

# List snapshots
moon backup --list

# Restore (refuses to overwrite live files unless confirmed)
moon restore --from ./backups/<snapshot>

# Restore + overwrite (after review)
moon restore --from ./backups/<snapshot> --confirm-overwrite
```

---

## 4. Backup rules

- Never overwrite the last known-good backup with an unverified backup (versioned snapshots).
- `.env` is excluded by design from `moon backup`; back up secrets separately with
  their own encryption key.
- Test actual restoration periodically.
- Encrypted cloud backup target can be attached for offsite 3-2-1 compliance.

---

## 5. Disaster recovery procedures

1. Verify checksums of the latest snapshot.
2. Restore the database and memory first (fastest path to continuity).
3. Restore tools/agents/config next.
4. Validate the runtime: `moon doctor`.
5. Re-seed knowledge base from the latest snapshot (or from memory if impossible).

---

## 6. Recovery checkpoints

| Event | Trigger | Recovery |
|---|---|---|
| Local service failure | `moon doctor` WARN/FAIL | `moon recover` / restart units |
| Sync interruption | `SYNCHRONIZING` → `ERROR` | `moon sync resume` with backoff |
| DB corruption | `moon doctor` FAIL | Restore last backup + validate |
| Disk failure | Storage alerts | Restore from backup |
| Cloud outage | `CLOUD_UNAVAILABLE` | Local-first fallback; queue sync |

---

## 7. Restore validation

After any restore:

- `moon doctor` → all PASS
- `moon status` → backend healthy
- `moon agent list` → agents healthy
- `moon tool list` → tools registered
- A known task can be resumed without error
