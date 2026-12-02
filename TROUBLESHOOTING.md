# MOON-AI — Troubleshooting

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Runbook:** diagnose → isolate → fix → verify.

---

## 1. Quick health checks

```bash
python -m moon doctor          # PASS/WARN/FAIL summary
python -m moon status          # backend /api/health
make serve                     # start (or restart) API + UI
```

---

## 2. Common issues

### 2.1 `moon doctor` shows FAIL

| Check | Fix |
|---|---|
| Python version | Python 3.10+ (3.14 tested) |
| `.env` missing/invalid | `cp -n .env.example .env` and fill in secrets |
| Ollama unreachable | Start Ollama + `ollama pull <model>` |
| DB locked/corrupt | `moon restore --from <backup>` |
| Port 8777 in use | `make stop` then `make serve` |

---

### 2.2 Terminal REPL won't start

- Confirm `.venv` is active or use `python -m moon` in an activated environment.
- Install with `python -m moon install` (bootstrap venv + deps + best-effort models).
- Run `python -m moon doctor` for exact diagnostics.

---

### 2.3 HTTP API on 8777 shows errors

- Check `make serve` output; it binds `0.0.0.0:8777`.
- For public access, terminate TLS at a reverse proxy — never expose the
  container directly to the internet.
- Token-gated endpoints require `MOON_TERMINAL_TOKEN`.

---

### 2.4 Models not loading

- Start Ollama: `ollama serve`
- List models: `ollama list`
- Pull the desired model: `ollama pull qwen3:0.6b` (or preferred)
- Set `MODEL=<model-name>` in `.env`
- Verify: `curl http://127.0.0.1:11434/api/tags`

---

### 2.5 Cloud mode is not responding

- Ensure `MOON_TERMINAL_TOKEN` is set (non-empty).
- Ensure the reverse proxy forwards to the token-gated API.
- Confirm DB adapter env vars (`DB_PROVIDER`, `DB_URL`) if using a cloud DB.
- See `CLOUD_MODE.md` for the provisioning checklist.

---

### 2.6 Sync hangs / fails

- State should be `SYNCHRONIZING` or `ERROR` when interrupted; run `moon sync status`.
- Retry with backoff: `moon sync resume`.
- Confirm network connectivity and the sync policy for private data.
- See `SYNCHRONIZATION.md` for queue semantics.

---

### 2.7 Tools fail silently

- Check `moon tool status` for each tool.
- Tools requiring hardware (GPU) may skip if resources are insufficient.
- Tool output is validated; see `AGENT_CONNECTIVITY.md` for per-tool details.

---

## 3. Diagnosis workflow

```bash
# 1) Machine readiness
python -m moon doctor

# 2) Backend health
curl -s http://127.0.0.1:8777/api/health

# 3) Model connectivity
curl -s http://127.0.0.1:11434/api/tags | python -m json.tool | head

# 4) Tools / agents
python -m moon tool list | head -20
python -m moon agent list | head -20

# 5) Logs
tail -n 50 app/logs/moon.log
```

---

## 4. Recovery

```bash
# Full recovery sequence
make stop
make clean          # optional; clears runtime data
make serve          # restart
python -m moon doctor
```

For backups: `moon backup --dir ./backups` then `moon restore --from <snapshot>`.

---

## 5. When to escalate

- Repeated `moon doctor` FAILs that are not addressed above.
- Data loss or suspected corruption (restore from backup).
- Suspected security incident (review audit log at `/security/audit`).
- Cloud provisioning questions (Neon/Supabase/Vercel) — contact the provider docs.
