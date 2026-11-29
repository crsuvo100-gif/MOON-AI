#!/usr/bin/env bash
# MOON-AI -- Neural Brain Command Center
# Portable one-command installer for Linux and macOS.
# For Windows or true cross-platform setup, use scripts/setup_repo.py.
#
# Usage:
#   ./scripts/install.sh [--yes] [--no-venv] [--no-symlink] [--no-launch]
#
# What it does:
#   1. Checks prerequisites (git, python3 >= 3.10)
#   2. Creates a virtual environment (.venv)
#   3. Installs dependencies and the package (pip install -e .)
#   4. Registers `moon` / `moon-terminal` CLI entry points on PATH
#   5. Copies .env.example to .env only when .env is absent (never overwrites secrets)
#   6. Runs `moon doctor` and an optional status probe
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$REPO_ROOT"

YES=0
NO_VENV=0
NO_SYMLINK=0
NO_LAUNCH=0

for arg in "$@"; do
    case "$arg" in
        --yes) YES=1 ;;
        --no-venv) NO_VENV=1 ;;
        --no-symlink) NO_SYMLINK=1 ;;
        --no-launch) NO_LAUNCH=1 ;;
        -h|--help)
            echo "Usage: $0 [--yes] [--no-venv] [--no-symlink] [--no-launch]"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg"
            exit 1
            ;;
    esac
done

echo "=== MOON-AI Installer ==="
echo "Project: $REPO_ROOT"

# --- Pre-flight ---
echo ""
echo "[1/6] Pre-flight checks..."
for cmd in git python3; do
    if ! command -v "$cmd" &>/dev/null; then
        echo "ERROR: $cmd not found. Install it first."
        exit 1
    fi
done

PYTHON_VER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
echo "  Python: $PYTHON_VER"
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)'; then
    echo "ERROR: Python 3.10+ required."
    exit 1
fi

# --- Create virtual environment ---
if [ "$NO_VENV" -eq 0 ]; then
    echo ""
    echo "[2/6] Creating virtual environment..."
    if [ -d .venv ]; then
        echo "  .venv already exists; reusing."
    else
        python3 -m venv .venv
    fi
    PYTHON_BIN="$REPO_ROOT/.venv/bin/python"
else
    echo ""
    echo "[2/6] (skipped venv creation, using system python3)"
    PYTHON_BIN="$(command -v python3)"
fi

# --- Install dependencies and package ---
echo ""
echo "[3/6] Installing dependencies..."
"$PYTHON_BIN" -m pip install --quiet --upgrade pip wheel setuptools
"$PYTHON_BIN" -m pip install --quiet -r "$REPO_ROOT/requirements.txt"
if [ -f "$REPO_ROOT/requirements-optional.txt" ]; then
    "$PYTHON_BIN" -m pip install --quiet -r "$REPO_ROOT/requirements-optional.txt" 2>/dev/null || true
fi

echo ""
echo "[4/6] Installing package (editable)..."
"$PYTHON_BIN" -m pip install --quiet -e .

# --- Register CLI entry points on PATH ---
echo ""
echo "[5/6] Registering moon / moon-terminal CLI on PATH..."
if [ "$NO_VENV" -eq 0 ]; then
    # Editable installs drop console scripts into .venv/bin. Make sure the
    # project root is importable from any working directory.
    for _candidate in "$REPO_ROOT"/.venv/lib/python*/site-packages/__editable__*.pth; do
        if [ -f "$_candidate" ]; then
            printf '\n# Add project root to sys.path so top-level modules are importable\nimport os,sys;_R=os.path.dirname(os.path.abspath(sys.prefix));sys.path.insert(0,_R)\n' >> "$_candidate"
            echo "  Fixed editable-install .pth: $_candidate"
            break
        fi
    done

    if [ "$NO_SYMLINK" -eq 0 ]; then
        mkdir -p "$HOME/.local/bin"
        ln -sfn "$REPO_ROOT/.venv/bin/moon" "$HOME/.local/bin/moon"
        ln -sfn "$REPO_ROOT/.venv/bin/moon-terminal" "$HOME/.local/bin/moon-terminal"
        echo "  Symlinks created in ~/.local/bin"
        if ! echo "$PATH" | tr ':' '\n' | grep -qx "$HOME/.local/bin"; then
            echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
            echo "  Added ~/.local/bin to PATH in ~/.bashrc"
        fi
    fi
else
    echo "  Skipped PATH symlinks (--no-venv). Use 'python -m moon ...' instead."
fi

# --- First-run configuration (never overwrite secrets) ---
echo ""
echo "[6/6] First-run configuration and health check..."
if [ ! -f "$REPO_ROOT/.env" ] && [ -f "$REPO_ROOT/.env.example" ]; then
    cp -n "$REPO_ROOT/.env.example" "$REPO_ROOT/.env"
    echo "  Created .env from .env.example (edit it with your secrets)."
else
    echo "  Existing .env preserved (secrets untouched)."
fi

if [ "$YES" -eq 0 ]; then
    echo "  Tip: run 'python -m moon setup' for the interactive first-run wizard."
fi

if ! "$PYTHON_BIN" -m moon doctor; then
    echo "  WARN: moon doctor reported issues; installation is still usable."
fi

if [ "$NO_LAUNCH" -eq 0 ]; then
    nohup "$PYTHON_BIN" -m moon status >/dev/null 2>&1 &
    sleep 4
    "$PYTHON_BIN" -m moon status 2>&1 | head -8 || true
fi

echo ""
echo "=== MOON-AI installation complete ==="
echo "  CLI:      moon / moon-terminal"
echo "  Module:   python -m moon"
echo "  Web UI:   http://127.0.0.1:8777"
echo "  Terminal: moon terminal"
echo "  First run: python -m moon setup"
echo ""
