# MOON-AI — Monitoring & Diagnostics

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02

---

## 1. Monitored resources

| Resource | Source |
|---|---|
| CPU / RAM / GPU / VRAM | `psutil` / Ollama API |
| Storage | filesystem stats |
| Models | Ollama model list + health |
| API latency | metrics (health endpoint) |
| Database | SQLite connection monitoring |
| Server | fastapi health + liveness |
| Tools / agents | health scores |
| Task queues / sync | queue metrics |
| Security events | audit log |

---

## 2. Dashboard & reports

- Health dashboard via the monitoring services.
- `moon monitor` command prints current state, resources, and health.
- Run reports are generated per run (`reports/run_report_*.md`).

---

## 3. Maintenance

- Self-diagnostics: `moon monitor --diagnostics`
- Recovery: `moon recover` after connectivity failure
- Backup: `moon backup --dir ./backups` (3-2-1 configured)

---

## 4. Security monitoring

- Audit logs of remote commands and approvals.
- Rate limiting (token bucket) prevents abuse.
- Prompt-injection defense at the model layer.

---

## 5. Performance

- Model routing is resource-aware (CPU/VRAM).
- Caching and lazy loading reduce startup cost.
- Full performance benchmarks are pending (see `FINAL_VERIFICATION_REPORT.md`).
