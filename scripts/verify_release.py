#!/usr/bin/env python3
"""Verify that a MOON-AI checkout is clean, synced, and green on GitHub.

The script is read-only apart from an optional ``git fetch`` and the
``moon doctor`` self-check. It is designed to be run from any machine after
``scripts/setup_repo.py`` has created the virtual environment.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPO = "crsuvo100-gif/MOON-AI"


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


class CommandError(RuntimeError):
    """Raised when an external command is missing or exits non-zero."""


def _run(argv: list[str]) -> subprocess.CompletedProcess[str]:
    try:
        proc = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
    except FileNotFoundError as exc:
        raise CommandError(f"missing command: {argv[0]}") from exc
    if proc.returncode != 0:
        message = (proc.stderr or proc.stdout).strip().replace("\n", " | ")
        raise CommandError(f"{' '.join(argv)} failed: {message}")
    return proc


def _git(*args: str) -> str:
    return _run(["git", *args]).stdout.strip()


def _gh(*args: str) -> str:
    return _run(["gh", *args]).stdout.strip()


def _find_moon(explicit: str | None) -> str:
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    candidates.extend(
        [
            str(ROOT / ".venv" / "bin" / "moon"),
            str(ROOT / ".venv" / "Scripts" / "moon.exe"),
            "moon",
        ]
    )
    for candidate in candidates:
        path = Path(candidate)
        if path.is_absolute():
            if path.exists():
                return str(path)
        elif shutil.which(candidate):
            return shutil.which(candidate) or candidate
    raise CommandError("moon executable not found; run scripts/setup_repo.py first")


def _check_fetch() -> tuple[bool, str]:
    _git("fetch", "origin", "--prune", "--quiet")
    return True, "origin refs updated"


def _check_clean() -> tuple[bool, str]:
    status = _git("status", "--porcelain")
    if status:
        return False, f"dirty working tree: {status.replace(chr(10), ' | ')}"
    return True, "working tree clean"


def _check_synced(branch: str) -> tuple[bool, str]:
    head = _git("rev-parse", "HEAD")
    origin = _git("rev-parse", f"origin/{branch}")
    remote_line = _git("ls-remote", "origin", f"refs/heads/{branch}")
    remote = remote_line.split()[0] if remote_line else ""
    ok = head == origin == remote and bool(head)
    return ok, f"HEAD={head} origin/{branch}={origin} remote={remote}"


def _check_tree(repo: str) -> tuple[bool, str]:
    head = _git("rev-parse", "HEAD")
    local_tree = _git("rev-parse", "HEAD^{tree}")
    remote_tree = _gh("api", f"repos/{repo}/commits/{head}", "--jq", ".commit.tree.sha")
    return local_tree == remote_tree, f"local={local_tree} remote={remote_tree}"


def _check_status(repo: str) -> tuple[bool, str]:
    head = _git("rev-parse", "HEAD")
    state = _gh("api", f"repos/{repo}/commits/{head}/status", "--jq", ".state")
    return state == "success", f"combined status={state}"


def _check_doctor(moon: str) -> tuple[bool, str]:
    proc = subprocess.run(
        [moon, "doctor"], cwd=ROOT, capture_output=True, text=True
    )
    output = (proc.stdout + "\n" + proc.stderr).strip()
    ok = proc.returncode == 0 and "RESULT: PASS" in output
    lines = output.splitlines()
    result_line = next((line.strip() for line in lines if "RESULT:" in line), "")
    detail = result_line or (" | ".join(lines[-3:]) if lines else "no output")
    return ok, detail


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=os.environ.get("MOON_REPO", DEFAULT_REPO))
    parser.add_argument("--branch", default="main")
    parser.add_argument("--moon", default=None, help="explicit moon executable")
    parser.add_argument("--no-fetch", action="store_true")
    parser.add_argument("--json", action="store_true", help="emit JSON results")
    args = parser.parse_args()

    results: list[CheckResult] = []

    def record(name: str, fn) -> None:
        try:
            ok, detail = fn()
        except Exception as exc:  # noqa: BLE001 - report every failure uniformly
            ok, detail = False, str(exc)
        results.append(CheckResult(name=name, ok=ok, detail=detail))

    if not args.no_fetch:
        record("git fetch", _check_fetch)
    record("working tree", _check_clean)
    record("remote sync", lambda: _check_synced(args.branch))
    record("tree identity", lambda: _check_tree(args.repo))
    record("GitHub status", lambda: _check_status(args.repo))
    try:
        moon = _find_moon(args.moon)
        record("moon doctor", lambda: _check_doctor(moon))
    except CommandError as exc:
        results.append(CheckResult(name="moon doctor", ok=False, detail=str(exc)))

    all_ok = all(item.ok for item in results)
    if args.json:
        print(json.dumps([asdict(item) for item in results], indent=2))
        print(json.dumps({"result": "PASS" if all_ok else "FAIL"}))
    else:
        for item in results:
            label = "PASS" if item.ok else "FAIL"
            print(f"[{label}] {item.name}: {item.detail}")
        print(f"RESULT: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
