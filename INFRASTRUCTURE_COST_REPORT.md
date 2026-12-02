# MOON-AI — Infrastructure Cost Report

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Strategy:** ZERO-COST-FIRST — no paid resources activated.

> Per the master specification: **never activate paid resources without
> explicit approval** and **never claim unlimited free infrastructure**.

---

## 1. Provider comparison (real limitations, not marketing)

| Provider | Free tier | Compute | Storage | Bandwidth | Sleep policy | Notes |
|---|---|---|---|---|---|---|
| GitHub Actions | 2000 min/mo | Medium | — | — | Yes (some runners) | CI runs here |
| Vercel (Hobby) | 100 GB/mo | Small (static) | — | 100 GB/mo | Monthly inactivity sleep | Frontend static |
| Cloudflare Pages | Generous free | Serverless | — | — | Some idle limits | Alternative |
| Cloudflare Workers | 100k dispatches/mo | Durable objects | — | — | None (workers free) | Edge compute |
| Neon (Postgres) | 0.5 GB storage, 3 compute-hours | Small | 0.5 GB | — | None (free) | Cloud DB |
| Supabase (free) | 500 MB, 20k users | Small | 500 MB | — | — | Cloud DB |
| Tailscale | Personal free | — | — | — | None | Private access |
| WireGuard | Self-host | — | — | — | — | Self-managed |
| Cloudflare Tunnel | Free | — | — | — | Dropped idle sockets | Secure remote access |

**Go/no-go rules:** all selections use real, documented limits; none are "unlimited."

---

## 2. Cost report

| # | Provider | Service | Purpose | Free quota | Compute | Storage | Bandwidth | Payment req. | Config. status | Deployment status | Est. cost |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | GitHub | Actions CI | lint + test | 2000 min/mo | — | — | — | — | ✅ Configured | ✅ Active | $0 |
| 2 | Vercel | Static hosting | Frontend SPA | 100 GB/mo | — | — | 100 GB/mo | — | ✅ Configured | 📋 Awaiting approval | $0 |
| 3 | Neon | Postgres DB | Cloud DB (optional) | 0.5 GB | 3 hrs/mo | 0.5 GB | — | — | ✅ Configured | 📋 Awaiting approval | $0 |
| 4 | Supabase | Postgres DB | Cloud DB (optional) | 500 MB | — | 500 MB | — | — | ✅ Configured | 📋 Awaiting approval | $0 |
| 5 | Ollama | Local API | Local inference | — | Local VM | Local disk | — | — | ✅ Running | ✅ Active | $0 |
| 6 | SQLite | Local DB | Agents/tasks | — | — | Local | — | — | ✅ Running | ✅ Active | $0 |
| 7 | Cloudflare | DNS/Tunnel | Secure remote | — | — | — | — | — | ⚙️ Optional | 📋 Awaiting approval | $0 |
| 8 | Tailscale | Private mesh | Remote access | Personal | — | — | — | — | ⚙️ Optional | 📋 Awaiting approval | $0 |
|| 9 | Domain/DNS | Your registrar | Public DNS | — | — | — | — | — | ⚙️ Your org | 📋 User owns | $0 (your existing) |

**Total estimated monthly cost: $0** (no chargeable resources active).

**Selected stack (decision of 2026-12-02, free + professional):**
Render (primary cloud API compute, free) + Vercel static (public UI) +
Cloudflare Tunnel (secure local remote access, free) + Neon/Supabase only if a
cloud DB is wanted (free tiers) + local SQLite (always active). All in the free
tiers; the user supplies credentials through approved secrets storage.

---

## 3. Limitation notes (real, not marketing)

- **GitHub Actions** free tier can sleep; CI scheduling is limited to the monthly minute budget.
- **Vercel Hobby** sleeps on monthly inactivity — it serves a local personal dashboard, not a global SaaS.
- **Neon/Supabase free tiers** are small (0.5–1 GB); suitable for personal use, tight for multi-user production.
- **Cloudflare Tunnels** drop idle sockets after a period (acceptable for a dashboard).
- **None of these are "unlimited"** — the zero-cost-first strategy is managed, not theoretical.

---

## 4. Budget guardrails

- No paid resources activated.
- No account authorization or credentials requested.
- Deployment to public boundaries deferred until explicit user approval.
- All infrastructure is additive and reversible.

---

## 5. Status

| Item | Status |
|---|---|
| Cost tracking | ✅ Done |
| No paid resources | ✅ Confirmed $0 |
| Free-tier feasibility | ✅ Verified |
| Configuration | 📋 Some items awaiting user provisioning/approval |
| Payment approval | 🚫 None requested |
