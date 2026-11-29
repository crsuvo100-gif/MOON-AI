"""Doctor must self-heal the two runtime databases it reports on."""

from __future__ import annotations

import shutil
import subprocess
import urllib.request
from pathlib import Path
from urllib.error import URLError

import main

ROOT = Path(__file__).resolve().parents[1]


def test_doctor_creates_missing_runtime_databases(tmp_path, monkeypatch, capsys) -> None:
    shutil.copy(ROOT / ".env.example", tmp_path / ".env.example")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)

    def offline(*_args, **_kwargs):
        raise URLError("offline test")

    monkeypatch.setattr(urllib.request, "urlopen", offline)

    assert main._cmd_doctor() == 0
    out = capsys.readouterr().out

    assert (tmp_path / "data" / "agents" / "agent_factory.db").is_file()
    assert (tmp_path / "data" / "executions.db").is_file()
    assert "not created yet" not in out
    assert "[PASS] db:data/agents/agent_factory.db: exists" in out
    assert "[PASS] db:data/executions.db: exists" in out
