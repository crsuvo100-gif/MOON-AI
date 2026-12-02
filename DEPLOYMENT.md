# MOON-AI — Deployment Guide

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Scope:** Local-first deployment, Docker, GitHub Actions, cloud (opt-in).

---

## 1. Prerequisites (local)

- Python 3.10+ (3.14 tested)
- `uv`/`pip` package manager
- `git`
- Ollama (optional; for local models)
- Docker (optional; for the portable container)

---

## 2. Installation

### 2.1 Local (developer)

```bash
git clone https://github.com/crsuvo100-gif/MOON-AI.git
cd MOON-AI
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate
pip install -e ".[dev]"
```

### 2.2 Configuration

```bash
cp .env.example .env
# edit .env:
#   MODEL=nemotron-3.5-bolt:latest
#   OLLAMA_BASE_URL=http://localhost:11434
#   MOON_PORT=8777
#   HERMES_PROVIDER=openrouter
#   HERMES_MODEL=nvidia/nemotron-3-super-120b:a12b
#   VOICE_PRESET=seductive
```

### 2.3 Start

```bash
# Terminal REPL (primary local interface)
make run
# OR
python -m moon

# HTTP API (same machine)
make live

# Containerized
docker compose up
# or
make container
```

### 2.4 Stop

```bash
# in the running terminal REPL:
/app > /exit
# or:
make stop
```

---

## 3. Offline operation

MOON runs fully offline. In the terminal REPL:

```text
/app > /offline          # force offline mode (state: OFFLINE)
/app > /offline --on     # enable local-only mode
/app > /online           # resume online (state: ONLINE)
```

Without Ollama, MOON still operates on local rules, tools, and memory
(`OFFLINE`/`LOCAL_ONLY` state). Models are optional.

---

## 4. Local development

```bash
make dev          # auto reload + debug
make test         # run the suite (unit/integration/optional)
make live         # start HTTP API
make build        # build wheel + sdist
make serve        # start API + UI at 8777
```

### 4.1 Environment

- `.venv` created automatically by `install.sh`.
- `requirements.txt` (core) + `requirements-optional.txt` (extras, best-effort).

---

## 5. Docker / Docker Compose

```bash
docker compose up -d
# health
docker compose ps
# logs
docker compose logs -f
# stop
docker compose down
```

- Binds `0.0.0.0:8777` inside the container. Put a reverse proxy (nginx/Caddy)
  or Cloudflare Tunnel in front for public access.
- `CMD` is: `uvicorn app.terminal_interface:app --host 0.0.0.0 --port 8777`.

---

## 6. CI/CD (GitHub Actions)

Pipelines live in `.github/workflows/`:

| Workflow | Purpose |
|---|---|
| `ci.yml` | lint, test, build (pushes/PRs) |
| `pyrefly-check.yml` | strict type checks |

Local CI equivalent:

```bash
make lint
make type-check
make test
make build
```

---

## 7. Cloud deployment (requires user approval)

> Cloud infrastructure is **configured but not deployed**. Do not activate paid
> resources without approval. See `INFRASTRUCTURE.md`.

1. Set `MOON_TERMINAL_TOKEN`.
2. Point the domain DNS to the reverse proxy (Cloudflare/Vercel).
3. Terminate TLS.
4. (Optional) Provision Neon/Supabase DB and set `DB_URL`.
5. Deploy the Docker image or use GitHub Actions.
6. Verify `/api/health`.

---

## 8. Synchronization

Local-first sync is handled by the Hybrid Router (see `SYNCHRONIZATION.md`).
Deployments are atomic; no manual DB migrations are required during sync.

---

## 9. Backup & restoration

```bash
moon backup --dir ./backups
moon restore --from ./backups/<snapshot>
```

Full procedure in `BACKUP_AND_RECOVERY.md`.

---

## 10. Troubleshooting

See `TROUBLESHOOTING.md` for the full runbook.
