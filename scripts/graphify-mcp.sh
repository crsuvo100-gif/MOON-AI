#!/usr/bin/env bash
# MCP server wrapper: makes sure graphify-out/graph.json exists and is current,
# then delegates to graphify-mcp (stdio). Logs go to stderr only - the MCP
# protocol uses stdout for JSON-RPC, so nothing may be printed there.
#
# Startup behaviour:
#   - graph missing/unreadable -> build it in the foreground (first run; can take
#     a few minutes, logs to stderr), exit 1 if that fails
#   - graph stale but present  -> start a detached rebuild and serve the current
#     graph immediately; the rebuild lands in the background and the next
#     connection picks it up
# Env:   GRAPHIFY_ROOT (repo root, default: parent of this script's directory)
#        GRAPHIFY_MCP_BIN (default: /home/meow/.local/bin/graphify-mcp)
set -uo pipefail

ROOT="${GRAPHIFY_ROOT:-$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)}"
BIN="${GRAPHIFY_MCP_BIN:-/home/meow/.local/bin/graphify-mcp}"
GRAPH="${1:-$ROOT/graphify-out/graph.json}"

if [[ ! -x "$BIN" ]]; then
  BIN="$(command -v graphify-mcp || true)"
fi
if [[ ! -x "$BIN" ]]; then
  printf '[graphify] graphify-mcp not found (set GRAPHIFY_MCP_BIN)\n' >&2
  exit 127
fi

if [[ -s "$GRAPH" ]]; then
  "$ROOT/scripts/graphify-ensure.sh" --bg
else
  "$ROOT/scripts/graphify-ensure.sh" --strict
fi

cd "$ROOT" && exec "$BIN" "$GRAPH"