#!/usr/bin/env bash
# Keep graphify-out/graph.json current before the MCP server or a git hook
# needs it. Rebuilds are AST-only (`graphify update`, no LLM) and serialized
# on graphify's own lock (.rebuild.lock) so a background hook rebuild and an
# MCP startup can never run two rebuilds at once.
#
# Usage:
#   graphify-ensure.sh              rebuild if stale (foreground; used by `make graph`)
#   graphify-ensure.sh --force      force a full rebuild (used by `make graph-fresh`)
#   graphify-ensure.sh --bg         stale? kick off a DETACHED rebuild and return at once
#   graphify-ensure.sh --strict     exit 1 when a needed rebuild fails (MCP first run)
#
# Modes in detail:
#   --bg    graph missing -> build in the foreground (something must serve it);
#           graph stale   -> spawn a detached rebuild and return immediately
#                           (the MCP keeps serving the current graph until it lands)
#   default/--strict   rebuild in the foreground; on failure exit 0 (hooks must
#   not block) or 1 with --strict (explicit CI use). A timeout skip (rc=2)
#   exits 0 without --strict and 1 with it.
#
# Env: GRAPHIFY_ROOT (repo root, default: parent of this script's directory)
#      GRAPHIFY_BUILD_TIMEOUT (per-build cap in seconds, default 600)
set -uo pipefail

# Absolute path so the detached child and the pgrep guard agree on the cmdline.
SELF="$(readlink -f -- "${BASH_SOURCE[0]}")"
BUILD_TIMEOUT="${GRAPHIFY_BUILD_TIMEOUT:-600}"

ROOT="${GRAPHIFY_ROOT:-$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)}"
OUT="${GRAPHIFY_OUT:-$ROOT/graphify-out}"
GRAPH="$OUT/graph.json"
# Rebuilds are serialized by graphify itself: `graphify update` takes
# graphify-out/.rebuild.lock (blocking when the CLI is used). This script
# deliberately does NOT take that lock - an external flock on the same inode
# would deadlock against graphify's own lock (two independent open file
# descriptions), which is exactly how an earlier version hung.
BG_LOG="$OUT/.graphify-ensure.log"

STRICT=0
FORCE=0
BG=0
FORCE_BG=0
for arg in "$@"; do
  case "$arg" in
    --strict) STRICT=1 ;;
    --force) FORCE=1 ;;
    --bg) BG=1 ;;
    --force-bg) FORCE_BG=1 ;;
    *) printf 'unknown option: %s\n' "$arg" >&2; exit 2 ;;
  esac
done

log() { printf '[graphify] %s\n' "$*" >&2; }

graphify_bin() {
  if command -v graphify >/dev/null 2>&1; then command -v graphify; return 0; fi
  for c in "$HOME/.local/bin/graphify" "$ROOT/.venv/bin/graphify"; do
    [[ -x "$c" ]] && { printf '%s\n' "$c"; return 0; }
  done
  return 1
}

# Cheap heuristic: does any indexed source have a newer mtime than the graph?
is_stale() {
  [[ -s "$GRAPH" ]] || return 0
  local newer
  newer=$(find "$ROOT" \
      \( -name .git -o -name graphify-out -o -name .venv -o -name venv \
         -o -name node_modules -o -name __pycache__ -o -name '.venv*' \) -prune -o \
      \( -type f \( -name '*.py' -o -name '*.pyi' -o -name '*.md' -o -name '*.mdx' \
         -o -name '*.js' -o -name '*.ts' -o -name '*.tsx' -o -name '*.jsx' \
         -o -name '*.toml' -o -name '*.yaml' -o -name '*.yml' -o -name '*.json' \
         -o -name '*.sh' -o -name '*.c' -o -name '*.h' -o -name '*.cpp' -o -name '*.go' \
         -o -name '*.rs' -o -name '*.java' -o -name '*.rb' -o -name '*.php' -o -name '*.sql' \) \
         -newer "$GRAPH" -print -quit \) 2>/dev/null)
  [[ -n "$newer" ]]
}

# 0 = rebuilt or already current, 1 = failed, 2 = skipped (busy/timeout)
rebuild() {
  local force="${1:-0}" build_timeout="${2:-600}" bin rc
  bin="$(graphify_bin)" || { log "graphify executable not found"; return 1; }

  mkdir -p "$OUT" || return 1

  if [[ "$force" -eq 0 ]] && ! is_stale; then
    log "graph is current"
    return 0
  fi

  log "sources changed since $GRAPH - rebuilding (AST only, no LLM)"
  # graphify serializes on .rebuild.lock; if a hook rebuild is running this
  # waits for it (bounded by build_timeout) rather than racing it.
  rc=0
  ( cd "$ROOT" && timeout --signal=TERM "$build_timeout" "$bin" update . >&2 ) || rc=$?
  if [[ "$rc" -eq 0 ]]; then
    log "graph rebuilt"
    return 0
  fi
  if [[ "$rc" -eq 124 ]]; then
    log "rebuild timed out after ${build_timeout}s; skipping"
    return 2
  fi

  if [[ -s "$GRAPH" ]]; then
    log "update failed; keeping existing graph"
    return 1
  fi

  # No graph yet: local code-only extract + cluster (no API key required).
  log "no graph yet; running code-only extract + cluster"
  if ( cd "$ROOT" && "$bin" extract . --code-only >&2 && "$bin" cluster-only . >&2 ); then
    log "graph created"
    return 0
  fi
  log "extract/cluster failed"
  return 1
}

spawn_bg_rebuild() {
  mkdir -p "$OUT" || return 1
  # One background rebuild at a time: an MCP reconnect (or a hook) must not
  # spawn a pile of overlapping builds.
  if pgrep -f -- "$SELF --force-bg" >/dev/null 2>&1; then
    log "background rebuild already running"
    return 0
  fi
  setsid nohup "$SELF" --force-bg >>"$BG_LOG" 2>&1 < /dev/null &
  disown 2>/dev/null || true
  log "stale graph; started background rebuild (log: $BG_LOG)"
}

# A graph we can actually serve: parses, non-empty, has nodes.
graph_usable() {
  [[ -s "$GRAPH" ]] || return 1
  command -v python3 >/dev/null 2>&1 || return 0
  python3 - "$GRAPH" <<'PY' 2>/dev/null
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(1)
nodes = d.get("nodes") or []
sys.exit(0 if nodes else 1)
PY
}

if [[ "$FORCE_BG" -eq 1 ]]; then
  # Child of a background rebuild: force it, never fail the caller.
  rebuild 1 "$BUILD_TIMEOUT"
  exit 0
fi

if ! graph_usable; then
  rc=0
  rebuild 1 "$BUILD_TIMEOUT" || rc=$?
  if [[ "$rc" -eq 0 ]]; then exit 0; fi
  [[ "$STRICT" -eq 1 ]] && exit 1
  exit 0
fi

if [[ "$FORCE" -eq 1 ]]; then
  rc=0
  rebuild 1 "$BUILD_TIMEOUT" || rc=$?
  [[ "$rc" -eq 0 ]] && exit 0
  [[ "$STRICT" -eq 1 ]] && exit 1
  exit 0
fi

if is_stale; then
  if [[ "$BG" -eq 1 ]]; then
    spawn_bg_rebuild
    exit 0
  fi
  rc=0
  rebuild 0 "$BUILD_TIMEOUT" || rc=$?
  case "$rc" in
    0) exit 0 ;;
    1) [[ "$STRICT" -eq 1 ]] && exit 1; exit 0 ;;
    2) [[ "$STRICT" -eq 1 ]] && exit 1; exit 0 ;;
  esac
fi
exit 0