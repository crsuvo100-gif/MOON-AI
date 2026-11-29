"""Tests for the cross-platform fresh-machine bootstrap script."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "setup_repo.py"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        env={**__import__("os").environ, "PYTHONPATH": ""},
    )


def test_help_exposes_portable_options() -> None:
    result = _run("--help")
    assert result.returncode == 0, result.stderr
    assert "--repo-url" in result.stdout
    assert "--no-clone" in result.stdout
    assert "--dry-run" in result.stdout


def test_dry_run_from_current_checkout() -> None:
    result = _run("--no-clone", "--skip-doctor", "--dry-run", "--extras", "hf,data")
    assert result.returncode == 0, result.stderr
    assert "pip install" in result.stdout
    assert ".[hf,data]" in result.stdout
    assert "--no-clone" not in result.stdout  # parsed, not echoed as an unknown option
