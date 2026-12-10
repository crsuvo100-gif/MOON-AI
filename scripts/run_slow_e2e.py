#!/usr/bin/env python3
"""Run the slow/e2e tier one test file per fresh pytest process.

Why: the full `-m "slow or e2e"` slice (102 tests) accumulates memory across
files and gets OOM-killed around test 92 in 3.7 GB sandboxes, even though the
same tests pass individually and in a 100-test run. Running each file in its
own interpreter keeps every test's assertions intact while resetting the
memory baseline between files.

Usage:
    python scripts/run_slow_e2e.py

Exits 0 only when every selected test passes.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = "slow or e2e"
FILE_COUNT = re.compile(r"^(tests/\S+\.py):\s+(\d+)\s*$")


def collect_files() -> dict[str, int]:
    """Map test file -> number of selected slow/e2e tests."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "--collect-only", "-q", "-m", MARKER],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode not in (0, 5):
        sys.stdout.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        return {}
    files: dict[str, int] = {}
    for line in proc.stdout.splitlines():
        match = FILE_COUNT.match(line.strip())
        if match:
            files[match.group(1)] = int(match.group(2))
    return files


def main() -> int:
    files = collect_files()
    if not files:
        print("No slow/e2e tests collected.")
        return 0

    total_passed = 0
    failed: list[str] = []
    for file in sorted(files):
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", file, "-m", MARKER, "--tb=short"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        match = re.search(r"(\d+) passed", proc.stdout)
        passed = int(match.group(1)) if match else 0
        if proc.returncode == 0:
            total_passed += passed
            print(f"PASS {file} ({passed} tests)")
        else:
            failed.append(file)
            print(f"FAIL {file}")
            sys.stdout.write(proc.stdout)
            sys.stderr.write(proc.stderr)

    print(
        f"\nSlow/e2e: {len(files) - len(failed)}/{len(files)} files passed, "
        f"{total_passed} tests passed"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())