"""Doctor must self-heal the two runtime databases it reports on."""

from __future__ import annotations

import shutil
import subprocess
import urllib.request
from pathlib import Path
from urllib.error import URLError

import pytest

import main
from app.brain import orchestrator as orchestrator_module

ROOT = Path(__file__).resolve().parents[1]


class _FakeOrchestrator:
    """Stand-in for the real orchestrator: this test covers DB self-heal only."""

    def __init__(self, settings=None):
        self._agents = {"fake": object()}
        self._tools = type(
            "_Tools",
            (),
            {"_registry": type("_Registry", (), {"tool_names": ["fake"]})()},
        )()

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass


@pytest.mark.timeout(60)
def test_doctor_creates_missing_runtime_databases(tmp_path, monkeypatch, capsys) -> None:
    shutil.copy(ROOT / ".env.example", tmp_path / ".env.example")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)

    def offline(*_args, **_kwargs):
        raise URLError("offline test")

    monkeypatch.setattr(urllib.request, "urlopen", offline)
    # Skip the real orchestrator probe (MCP/DB/model startup) so the doctor
    # stays fast and deterministic; it used to take minutes and needed a 400s
    # manual timeout to finish.
    monkeypatch.setattr(orchestrator_module, "Orchestrator", _FakeOrchestrator)

    assert main._cmd_doctor() == 0
    out = capsys.readouterr().out

    assert (tmp_path / "data" / "agents" / "agent_factory.db").is_file()
    assert (tmp_path / "data" / "executions.db").is_file()
    assert "not created yet" not in out
    assert "[PASS] db:data/agents/agent_factory.db: exists" in out
    assert "[PASS] db:data/executions.db: exists" in out
