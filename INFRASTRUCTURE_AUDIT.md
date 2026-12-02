# MOON-AI — Infrastructure Audit

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02

---

## 1. Infrastructure overview

```
┌──────────────────────────────────────────────────────────────┐
│  GLOBAL ONLINE (optional)                                     │
│  Vercel static hosting + GitHub Actions CI + FastAPI deploy   │
│  DNS/HTTPS managed by domain provider (purchased by user)     │
└──────────────────────────┬───────────────────────────────────┘
                           │ HTTPS + token gate
┌──────────────────────────▼───────────────────────────────────┐
│  CLOUD CORE (optional, global)                                │
│  FastAPI backend (0.0.0.0:8777) + Token auth + DB adapter     │
│  Optional cloud DB (Neon/Supabase)                            │
│  Background jobs via systemd timers (monitor/watchdog)        │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│  LOCAL CORE (primary) — runs on user's Kali machine           │
│  python -m moon (terminal REPL + HTTP API:8777)               │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│  │  SQLite DB  │ │  Long-term  │ │  Ollama VM  │            │
│  │  (agents/   │ │  memory     │ │  25 models  │            │
│  │   tools/    │ │  (JSONL)    │ │  local      │            │
│  │   tasks/)   │ │             │ │  inference  │            │
│  └─────────────┘ └─────────────┘ └─────────────┘            │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│  │  Tools/Func │ │  Agent sys  │ │  Security   │            │
│  │  Factory    │ │  (41 agents)│ │  & sandbox  │            │
│  └─────────────┘ └─────────────┘ └─────────────┘            │
└──────────────────────────────────────────────────────────────┘
```

---

## 2. Hosted / cloud infrastructure

| Service | Purpose | Free-tier feasibility | Notes |
|---|---|---|---|
| Vercel (static) | Serve frontend SPA | Yes (hobby tier) | `vercel.json` present |
| GitHub Actions | CI (lint + test) | Yes (2000 min/mo) | workflows in .github/workflows |
| Cloudflare Pages/Wrangler | Alternative static host | Yes (workers free tier) | Not primary config |
| Cloudflare Tunnel | Secure remote access to local | Free | Evaluated (see `CLOUD_MODE.md`) |
| WireGuard / Tailscale | Private network access | Tailscale free tier | Evaluated |
| Neon (Postgres) | Cloud DB | Yes (free tier) | Provider abstraction |
| Supabase (Postgres) | Cloud DB | Yes (free tier) | Provider abstraction |
| Ollama cloud | Cloud inference | Optional | Local preferred |

**Provider limitations (real, not marketing):**

- **GitHub Actions:** 2000 min/month on free tier; free tier can sleep on some
  runners; self-hosted runners can run longer. Limits are real, not marketing.
- **Vercel:** free Hobby tier has a monthly inactivity sleep; 100 GB bandwidth
  monthly; enough for a local personal dashboard, not a high-traffic SaaS.
- **Neon:** free tier has compute-hours + 0.5 GB storage; sufficient for dev,
  tight for production.
- **Cloudflare Tunnel:** free under the free plan; idle sockets are dropped by
  Cloudflare after a period (tolerable for a personal dashboard).
- **Tailscale:** free personal license; 지자체는 상황에 따라 다름.

**Decision:** MOON uses GitHub Actions + Vercel as the primary free-tier global
targets, with Neon/Supabase as optional cloud DB via the provider abstraction.
Cloud core is **configured but not deployed** (no paid resources activated).

---

## 3. Local infrastructure

| Resource | State | Notes |
|---|---|---|
| Python venv | ✅ Present | `.venv` (3.14.10) |
| Ollama | ✅ Running | 25 local models |
| SQLite DB | ✅ Present | `data/` (agents, tools, tasks) |
| Long-term memory | ✅ Present | `app/logs/long_term.jsonl` |
| Logs | ✅ Present | `app/logs/*.jsonl` |
| Backups | 📋 Configured | `moon backup`/`restore` (dir not yet populated) |
| Plugins | ✅ Present | 5 installed |
| Skills | ✅ Present | 275 skill docs |
| Data | ✅ Present | 2481 files |

---

## 4. Infrastructure cost report (summary)

| Resource | Cost | Status |
|---|---|---|
| Local compute (Kali) | $0 | ✅ Local-first |
| SQLite (local) | $0 | ✅ |
| Ollama (local) | $0 | ✅ |
| GitHub Actions (CI) | $0 | ✅ Free tier |
| Vercel static hosting | $0 | ✅ Free tier |
| Cloud Neon DB | $0 | ✅ Configured, not activated |
| Cloud Supabase DB | $0 | ✅ Configured, not activated |
| Domain / DNS | $0 (user's existing) | 📋 Not charged here |
| Paid services | $0 | 🚫 None activated (no chargeable resources used) |

Full report in `INFRASTRUCTURE_COST_REPORT.md`.

---

## 5. Infrastructure decisions

- **Local-first:** The local core is the primary runtime; cloud is additive.
- **Zero-cost-first:** Free tiers only; no paid resources activated.
- **Offline-capable:** SQLite + Ollama + local memory guarantee offline operation.
- **Model-independent:** 3-tier fallback (local → openai-compatible →
  openrouter/huggingface) so no single provider is required.
- **Extensible:** provider adapters for future model/cloud providers.
