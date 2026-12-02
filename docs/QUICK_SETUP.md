# QUICK SETUP — remaining deployment steps
#
# Items 1 and 2 are console-account steps you perform once below.
# Item 3 is already done locally (token applied to .env + service restarted).

# ---------------------------------------------------------------------------
# Item 1 — Free-tier database account (Neon or Supabase)
# ---------------------------------------------------------------------------
# Choose ONE. Both give you a `postgres://` connection string.
#
# NEON (free tier):
#   1. Sign up at https://neon.tech → "New Project" (e.g. moon-dev)
#   2. In the project, go to "Connection details" → copy the
#      "Project connection string (.psycopg2)" value
#   3. Set the env var:
#        export MOON_DATABASE_URL=postgres://<user>:<password>@<host>:<port>/<db>
#      On the target host, add this exact value (2 lines) to .env:
#        MOON_DATABASE_URL=postgres://...
#   4. Verify locally:  curl -s http://localhost:8777/api/memory/health | grep -i 'database'
#
# SUPABASE (free tier):
#   1. Sign up at https://supabase.com → "New project" → copy the
#      "Connection String" (host=.. port=5432 dbname=postgres)
#   2. Same env var workflow as Neon:
#        MOON_DATABASE_URL=postgresql://postgres:fp_<anon>@db._supabase.co:5432/postgres
#   3. Verify with the same curl command above.

# ---------------------------------------------------------------------------
# Item 2 — Vercel project + linked env vars
# ---------------------------------------------------------------------------
# One-time commands (run on the host where you deploy):
#
#   vercel login                                    # authorize once
#   cd /home/meow/Projects/MOON-AI
#   vercel link                                   # register the project (name it moon-ai)
#   vercel env add MOON_TERMINAL_TOKEN --scope=<your-username>
#     # answer "use existing value" with the 64-hex token you set in .env
#   vercel env add MOON_DATABASE_URL --scope=<your-username>
#     # paste the postgres:// string from step 1
#   vercel deploy --prod                          # first production deploy
#
# vercel.json already routes "/" → /moon_terminal.html, so the Browser HUD
# loads from the Vercel domain (e.g. https://moon-ai.vercel.app/).
#
# After deploy, verify in the Vercel project UI:
#   Settings → Environment Variables → .env.local
#     • MOON_TERMINAL_TOKEN  (64 hex)
#     • MOON_DATABASE_URL    (your postgres URL)

# ---------------------------------------------------------------------------
# Item 4 — WireGuard / Tailscale peer (optional, template provided)
# ---------------------------------------------------------------------------
#   1. Create the template file:
#        cp scripts/cloudflare_tunnel/wg-peer-template.conf /tmp/wg-peer.conf
#   2. Paste a real key pair from your provider's console:
#        - WireGuard : [Peer] PublicKey (the hub) + your private key
#        - Tailscale : same shape under the Tailscale sections
#   3. Import into your access provider's console.
#   4. Confirm the tunnel endpoint is the Cloudflare Worker domain;
#      NOT a raw port. Verify with `ss -tlnp | grep 8777` that only
#      127.0.0.1:8777 is bound locally and nothing else.
#
# Item 3 (local) — token already set; no console step needed.
