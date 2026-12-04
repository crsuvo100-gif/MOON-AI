#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# MOON-AI rebuild pipeline (code-oss aware)
#
# Reproducible rebuild of MOON-AI: fresh/verified virtualenv -> core deps ->
# editable install -> layout arrange -> byte-compile -> package build ->
# pytest -> live smoke -> code-oss extension check.
#
# Usage:
#   scripts/rebuild.sh                 full rebuild (reuse .venv)
#   scripts/rebuild.sh --clean-venv    recreate .venv from scratch
#   scripts/rebuild.sh --no-tests      skip pytest (still runs smoke)
#   scripts/rebuild.sh --open          additionally open moon.code-workspace in code-oss
#   scripts/rebuild.sh --check-extensions
#                                      only verify code-oss extension availability
#                                      and exit (0 = all core present)
#
# Never deletes source, never touches git. Exit code is the pipeline result.
# ---------------------------------------------------------------------------
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PY="$ROOT/.venv/bin/python"
EXT_DIR="${EXT_DIR:-$HOME/.vscode-oss/extensions}"
LOGDIR="$ROOT/reports"
LOG="$LOGDIR/rebuild-$(date +%Y%m%d-%H%M%S).log"
mkdir -p "$LOGDIR"

exec > >(tee -a "$LOG") 2>&1

CLEAN_VENV=0
OPEN=0
CHECK_ONLY=0
SKIP_TESTS=0

for arg in "$@"; do
  case "$arg" in
    --clean-venv)      CLEAN_VENV=1 ;;
    --open)            OPEN=1 ;;
    --check-extensions) CHECK_ONLY=1 ;;
    --no-tests)        SKIP_TESTS=1 ;;
    -h|--help)
      sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "[rebuild] ERROR: unknown argument: $arg" >&2; exit 2 ;;
  esac
done

log()  { printf '\n[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }
warn() { printf '[%s] WARN: %s\n' "$(date +%H:%M:%S)" "$*"; }
die()  { printf '[%s] ERROR: %s\n' "$(date +%H:%M:%S)" "$*" >&2; exit 1; }

# "id version" for every extension found in EXT_DIR
ext_list() {
  local d
  for d in "$EXT_DIR"/*/; do
    [ -f "$d/package.json" ] || continue
    python3 - "$d/package.json" <<'PY' 2>/dev/null
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(0)
pid = d.get("publisher", "") + "." + d.get("name", "")
if pid:
    print(pid, d.get("version", "?"))
PY
  done
}

check_extensions() {
  local -a required=(
    automaitiq.hermes-agent
    formulahendry.acp-client
    omercnet.vscode-acp
    ms-python.python
    charliermarsh.ruff
    ms-python.mypy-type-checker
    meta.pyrefly
    ms-python.black-formatter
    ms-python.pylint
    eamodio.gitlens
    github.vscode-pull-request-github
    rangav.vscode-thunder-client
    jagreehal.rundebug
    ms-vscode.js-debug
    ms-python.debugpy
  )
  local list missing=0 total=0 id ver
  list="$(ext_list)"
  echo "code-oss extension directory: $EXT_DIR"
  for id in "${required[@]}"; do
    total=$((total + 1))
    if ver="$(printf '%s\n' "$list" | awk -v id="$id" '$1 == id { print $2; exit }')"; then
      printf '  [ok]      %-40s %s\n' "$id" "$ver"
    else
      printf '  [missing] %-40s -\n' "$id"
      missing=$((missing + 1))
    fi
  done
  printf '\n%d/%d core extensions present\n' "$((total - missing))" "$total"
  [ "$missing" -eq 0 ]
}

# ---------------------------------------------------------------------------
# Extension-only mode
# ---------------------------------------------------------------------------
if [ "$CHECK_ONLY" -eq 1 ]; then
  check_extensions || { echo "[rebuild] result: FAIL (missing core extensions)"; exit 1; }
  echo "[rebuild] result: OK (all core code-oss extensions present)"
  exit 0
fi

# ---------------------------------------------------------------------------
# Main rebuild
# ---------------------------------------------------------------------------
log "MOON-AI rebuild (code-oss integration)"
log "root        : $ROOT"
log "log         : $LOG"

if [ "$CLEAN_VENV" -eq 1 ]; then
  log "clean-venv: removing .venv"
  rm -rf "$ROOT/.venv"
fi

if [ ! -x "$PY" ]; then
  log "creating virtualenv (.venv)"
  python3 -m venv "$ROOT/.venv" || die "python3 -m venv failed"
fi

log "upgrading pip / wheel / setuptools"
"$PY" -m pip install --quiet --upgrade pip wheel setuptools || die "pip upgrade failed"

log "installing core requirements"
"$PY" -m pip install --quiet -r requirements.txt || die "requirements.txt install failed"

log "installing project (editable)"
"$PY" -m pip install --quiet -e . || die "editable install failed"

log "arranging project folder layout"
make --no-print-directory arrange || die "make arrange failed"

log "byte-compiling all sources"
"$PY" -m compileall -q -f \
  -x '(\.venv|/build/|/\.git/|/\.pytest_cache/)' . \
  || die "byte-compilation failed"

log "building/installing the MOON-AI package (no deps)"
"$PY" -m pip install --quiet --no-deps --force-reinstall . || die "package build/install failed"

if [ "$SKIP_TESTS" -eq 0 ]; then
  log "running pytest"
  "$PY" -m pytest tests -q || die "pytest failed"
fi

log "running live smoke pipeline"
"$PY" scripts/live_smoke_pipeline.py || die "live smoke pipeline failed"

log "checking code-oss extensions"
if check_extensions; then
  log "extensions: OK"
else
  warn "extensions: some core extensions are missing (see list above)"
fi

log "rebuild summary"
printf '  venv      : %s\n' "$PY"
printf '  python    : %s\n' "$("$PY" -V 2>&1)"
printf '  extensions: %s\n' "$EXT_DIR"
printf '  log       : %s\n' "$LOG"

if [ "$OPEN" -eq 1 ]; then
  log "opening moon.code-workspace in code-oss"
  if ! pgrep -x Xvfb >/dev/null 2>&1 && [ -z "${DISPLAY:-}" ]; then
    Xvfb :99 -screen 0 1280x1024x24 >/dev/null 2>&1 &
    sleep 1
    export DISPLAY=:99
  fi
  setsid code-oss "$ROOT/moon.code-workspace" --no-sandbox --disable-gpu \
    --enable-unsafe-swiftshader >/dev/null 2>&1 < /dev/null &
  log "editor launch requested (pid $!)"
fi

log "REBUILD OK"
exit 0