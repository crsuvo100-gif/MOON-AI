# MOON-AI — Public-Ready Infrastructure

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Note:** Cloud core is CONFIGURED but not DEPLOYED. Activation and deployment
require explicit user approval (no paid resources, no credentials).

---

## 1. Global-Online infrastructure (optional)

MOON's global layer is additive to the local core and remains available when the
local machine is off.

### 1.1 Components

| Component | Role | Status |
|---|---|---|
| Vercel static hosting | Serves the public web app + API proxy | ✅ Configured (`vercel.json`) |
| FastAPI backend | `app.terminal_interface:app` on `0.0.0.0:8777` (Docker) | ✅ Configured |
| HTTPS | TLS via Cloudflare/WAF/domain | ⚙️ Configure (domain owner) |
| Token auth | `MOON_TERMINAL_TOKEN` | ⚙️ Configure |
| Cloud DB (optional) | Neon/Supabase via provider adapter | ⚙️ Configure |
| Systemd timers | `moon-monitor.timer` / `moon-watchdog.timer` | ✅ Configured |

### 1.2 Deployment targets

- **Render (Docker)** — primary cloud compute & API backend (free tier, 750 h/mo);
  `scripts/deploy.sh` already targets it; `MOON-AI_MEMORY_PATH` points at a
  persistent disk (`/data/memory`).
- **Vercel / Cloudflare Pages** — static frontend + edge proxy for the public UI
  (free tiers).
- **Cloudflare Tunnel** — secure remote access to the local instance (no open
  ports, free).
- **GitHub Actions** — CI (lint + test + build) on free tier.

---

## 2. Local-offline infrastructure (primary)

The local core is the authoritative, self-contained runtime.

### 2.1 Components

| Component | Role | Status |
|---|---|---|
| Ollama | Local inference (`http://127.0.0.1:11434`) | ✅ Running (25 models) |
| SQLite | Agents, tools, tasks, config | ✅ Running |
| Long-term memory | `app/logs/long_term.jsonl` | ✅ Running |
| Tool Factory | 41 sandboxed tools | ✅ Running |
| Agent system | 41 agents | ✅ Running |
| Local API | WebSocket terminal + REST on 8777 | ✅ Running |
| Logs/metrics | `app/logs/`, health endpoints | ✅ Running |

### 2.2 Offline capability tiers

| Tier | Description | Status |
|---|---|---|
| 1 — Fully offline | No network needed | ✅ Verified |
| 2 — Local, needs pre-downloaded model | Models pre-pulled (4 ready) | ✅ Verified |
| 3 — Cloud-dependent | Sync, remote API, cloud DB | ⚙️ Configured, waiting for deployment |

---

## 3. Global-access architecture

```
Public users
   │  HTTPS (domain/TLS) + optional token
   ▼
[ Vercel static UI + proxy ]  →  static app
   │  (edge)
   ▼
[ Render FastAPI API :8777 (token-gated, Docker) ]   ←  cloud compute
   │  token (bypass via Cloudflare Tunnel)
   ▼
[ MOON local core (Kali) ]   ←  primary execution
   │
   ├── Ollama (local inference)
   ├── SQLite / memory
   ├── Tools / agents
   └── Hybrid router (sync + failover)
```

- **Public cloud services** and **private local services** are separated by the
  token gate + network segmentation.
- The local machine is never exposed directly: a reverse proxy/Cloudflare Tunnel
  terminates TLS and forwards to the token-protected API.

---

## 4. Authentication & authorization

- Local (default): off (single-user).
- Remote: require `MOON_TERMINAL_TOKEN`. Legacy aliases supported but should be
  disabled for public use.
- Sensitive/destructive operations require approval.
- Audit logging is enabled for all remote command surfaces.

---

## 5. Deployment checklist (requires approval)
- [ ] Set `MOON_TERMINAL_TOKEN` (strong value)
- [ ] Create a free Render Web Service from the repo; set `MOON_TERMINAL_TOKEN`,
      `MOON-AI_MEMORY_PATH=/data/memory`, and `PORT`; attach the free persistent disk
- [ ] (Optional) Provision Neon/Supabase DB; set `DB_URL` + `DB_PROVIDER`
      (adapters already configured)
- [ ] Serve the public UI through Vercel (pre-configured `vercel.json`); skip when
      the app exposes only the API
- [ ] Point domain DNS → Vercel edge proxy, or use the free Render URL
      `https://<app>.onrender.com`
- [ ] Terminate TLS (Cloudflare or domain registrar)
- [ ] Deploy Docker image / GitHub Actions on push
- [ ] (Optional) Cloudflare account + API token → run
      `scripts/cloudflare_tunnel/setup.sh` to reach the local instance from anywhere
- [ ] Verify `/api/health` and token-gated commands
- [ ] Run `moon doctor` against the deployed instance

---

## 6. Security notes for cloud mode

- Never expose `0.0.0.0:8777` directly to the internet without a front-facing
  TLS proxy and token gate.
- Keep secrets in `.env` (gitignored); rotate the API token periodically.
- Audit log all remote commands.
- Rate limiting and input validation apply to all remote surfaces.
