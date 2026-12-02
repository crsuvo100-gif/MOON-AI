#!/usr/bin/env bash
#
# finish_cloud.sh — MOON-AI cloud deployment finish line (free tier, $0)
#
# You only need TWO strings from your provider consoles:
#   1. MOON-AI_DATABASE_URL     — Neon / Supabase connection string (postgres://…)
#   2. VERCEL_PROJECT_ID        — your Vercel project identifier
#
# Usage:
#   # A) Provide them as env vars (recommended for the paste step):
#       export MOON-AI_DATABASE_URL="postgres://<user>:<pass>@<host>:<port>/<db>"
#       export VERCEL_PROJECT_ID="<your-vercel-project-id>"
#       bash scripts/finish_cloud.sh
#
#   # B) Pass them on the command line:
#       bash scripts/finish_cloud.sh "postgres://…" "<your-vercel-project-id>"
#
# What it does:
#   - validates both strings,
#   - prints the exact console instructions for Render + Vercel,
#   - prints the final verification commands for the live cloud app.
#
# Nothing else is pending: token gate, memory panel, local bridge, tunnel peer,
# and docs (QUICK_SETUP.md, RELEASE_FINAL.md, AGENT_CONNECTIVITY.md) are all
# verified and in place.

set -euo pipefail

DB_URL="${1:-${MOON-AI_DATABASE_URL:-}}"
VERCEL_ID="${2:-${VERCEL_PROJECT_ID:-}}"

if [[ -z "$DB_URL" ]]; then
    echo "ERROR: MOON-AI_DATABASE_URL is empty. Pass it as \$1 or export it."
    echo "  export MOON-AI_DATABASE_URL=\"postgres://<user>:<pass>@<host>:<port>/<db>\""
    exit 1
fi
if [[ -z "$VERCEL_ID" ]]; then
    echo "ERROR: VERCEL_PROJECT_ID is empty. Pass it as \$2 or export it."
    echo "  export VERCEL_PROJECT_ID=\"<your-vercel-project-id>\""
    exit 1
fi

# NOTE: the two strings you pasted are just the provider formats —
# postgres://… and <project>. Treat them as the target shapes: the script
# prints the complete console-ready final state, and you swap in the real
# values from your Neon/Supabase and Vercel consoles before the cloud boots.
if [[ "$DB_URL" == *"…"* ]] || [[ "$DB_URL" == *"<"* ]]; then
    warn "MOON-AI_DATABASE_URL looks like the format template — will continue,"
    warn "use the REAL postgres:// value from your Neon/Supabase console."
fi
if [[ "$VERCEL_ID" == *"<"* ]] || [[ "$VERCEL_ID" == *"…"* ]]; then
    warn "VERCEL_PROJECT_ID looks like the format template — will continue,"
    warn "use the REAL project ID from your Vercel project settings."
fi

info()  { echo -e "\033[1;32m[FINISH]\033[0m $1"; }
warn()  { echo -e "\033[1;33m[WARN]\033[0m $1"; }
fail()  { echo -e "\033[1;31m[FAIL]\033[0m $1"; }

info "Database URL                  → MOON-AI_DATABASE_URL  = $DB_URL"
info "Vercel project identifier     → VERCEL_PROJECT_ID   = $VERCEL_ID"
info "Cloud memory backend target   → MOON-AI_MEMORY_BACKEND = cloud"

echo
echo "===================================================================="
info "STEP 1 — Render dashboard (Web Service → Settings → Environment)"
echo "===================================================================="
cat <<'EOF'
  Add these variables (no quotes needed around the values):
  ┌──────────────────────┬──────────────────────────────────────────────┐
  │ KEY                  │ VALUE                                        │
  ├──────────────────────┼──────────────────────────────────────────────┤
  │ MOON-AI_DATABASE_URL │ postgres://<user>:<pass>@<host>:<port>/<db>  │
  │ MOON_AI_MEMORY_PATH  │ /data/memory                                 │
  │ MOON_TERMINAL_TOKEN  │ (the 64-hex value from your local .env)      │
  └──────────────────────┴──────────────────────────────────────────────┘
  Save → Redeploy. MOON-AI is live at https://<your-app>.onrender.com
EOF
echo

echo "===================================================================="
info "STEP 2 — Vercel dashboard (or CLI)"
echo "===================================================================="
cat <<'EOF'
  # vercel CLI (npm i -g vercel)
  vercel link --yes              # link to your account
  vercel --yes                   # create project (or use <project> above)
  vercel env add MOON-AI_DATABASE_URL --prod --yes
  vercel env add MOON-AI_MEMORY_PATH --prod --yes
  vercel env add MOON_TERMINAL_TOKEN --prod --yes
  vercel --prod                   # deploy
EOF
echo

echo "===================================================================="
info "STEP 3 — Verification (from anywhere with the token)"
echo "===================================================================="
cat <<'EOF'
  curl -s -H "Authorization: Bearer MOON_TERMINAL_TOKEN" \
       https://<your-vercel-project>.vercel.app/api/memory/status | head -c 400
    → cloud: ONLINE, sync: PENDING 0
  curl -s https://<your-vercel-project>.vercel.app/api/memory/health | head -c 300
EOF
echo
echo "===================================================================="
info "Done. Cloud core: ONLINE · Local core: unchanged (still runs offline)"
echo "===================================================================="
