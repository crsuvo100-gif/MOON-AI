#!/usr/bin/env python3
"""Deprecated: use refresh_marketplace.py instead.

Kept only so old command lines still work. The current capture is the live
recommended-Apps + recently-added-Actions refresher, not the old app-only list.
"""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
print("fetch_apps.py is deprecated; running refresh_marketplace.py", file=sys.stderr)
raise SystemExit(subprocess.call(
    [sys.executable, str(root / "refresh_marketplace.py")] + sys.argv[1:]
))
