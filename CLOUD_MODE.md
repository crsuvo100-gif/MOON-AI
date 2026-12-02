# MOON-AI — Cloud Mode Guide

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Scope:** Cloud core is CONFIGURED but NOT DEPLOYED. Activation is blocked at
explicit approval gates (no paid resources).

---

## 1. What cloud mode provides

| Capability | Status |
|---|---|
| Public web interface | ✅ Configured (Vercel static + FastAPI) |
| Secure remote APIs | ✅ Configured (token-gated) |
| Authentication | ✅ Configured (MOON_TERMINAL_TOKEN) |
| Remote access | ✅ Configured (reverse proxy + DNS) |
| Optional cloud DB | ✅ Configured (Neon/Supabase adapter) |
| Background jobs | ✅ Configured (systemd timers) |
| Monitoring + notifications | ✅ Configured |
| Deployment management | ✅ Configured (GitHub Actions + Docker) |
| Cloud sync | ✅ Configured (hybrid router) |

---

## 2. Prerequisites (all manual, free tier)

1. **Cloud provider accounts** — Neon, Supabase, Vercel (free tiers).
2. **Domain + DNS** (optionally already owned by the user).
3. **User approval** — explicit, per the master specification.

> No credentials are requested here. Cloud accounts are provisioned only after
> explicit user approval and are managed by the user's own accounts.

---

## 3. Cloud provisioning checklist

| Step | Action | Owner |
|---|---|---|
| 1 | Create free-tier Neon/Supabase project | User |
| 2 | Set `DB_PROVIDER` + `DB_URL` in `.env` | User / MOON |
| 3 | Point domain DNS to Vercel reverse proxy | User |
| 4 | Terminate TLS (Cloudflare or registrar) | User |
| 5 | Set `MOON_TERMINAL_TOKEN` | User |
| 6 | Deploy Docker image / GitHub Actions | MOON (with approval) |
| 7 | Verify `GET /api/health` | MOON |

---

## 4. Cloud-only features

These remain cloud-dependent and are unavailable while offline:

- Cloud database queries (optional)
- Remote API access for other devices
- Cloud model endpoints (OpenAI-compatible, OpenRouter, HuggingFace) via router
- Cloud synchronization of memory/notes
- Cloud alerts/reminders

---

## 5. Security notes for cloud mode

- Token gate is required for remote access.
- Reverse proxy (nginx/Caddy/Cloudflare Tunnel + TLS) terminates HTTPS.
- Rate limiting and input validation apply to all remote surfaces.
- Audit logging enabled.
- Never expose the container's `0.0.0.0:8777` without the front-facing proxy.
