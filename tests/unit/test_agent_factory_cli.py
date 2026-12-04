"""Tests for the agent factory maintenance CLI (app/agent_factory/cli.py)."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pytest

from app.agent_factory import cli as agents_cli
from app.agent_factory.models import AgentFactoryRecord
from app.agent_factory.store import AgentStore

OLD = 30  # days
RECENT = 1


def _make_agent(root: Path, stage: str, name: str, age_days: int = OLD) -> Path:
    """Create a staging-style agent directory with a spec, module and test."""
    agent_dir = root / stage / name
    agent_dir.mkdir(parents=True)
    ts = time.time() - age_days * 86400
    for suffix in (".py", ".md"):
        path = agent_dir / f"gen_{name}{suffix}"
        path.write_text(f"# {name}\n")
        os.utime(path, (ts, ts))
    os.utime(agent_dir, (ts, ts))
    return agent_dir


def _record(agent_id: str, status: str = "staging") -> AgentFactoryRecord:
    return AgentFactoryRecord(
        agent_id=agent_id,
        name=agent_id,
        version="1.0.0",
        status=status,
        stage=status if status != "active" else "approved",
        risk_level="low",
        description="test agent",
    )


def _db_with_records(root: Path, *records: AgentFactoryRecord) -> Path:
    db_path = root / "agent_factory.db"
    store = AgentStore(db_path)
    try:
        for rec in records:
            store.upsert_agent(rec)
    finally:
        store.close()
    return db_path


def test_status_counts_dirs_and_records(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _make_agent(tmp_path, "staging", "staged_old")
    _make_agent(tmp_path, "staging", "staged_recent", age_days=RECENT)
    _make_agent(tmp_path, "approved", "approved_one")
    _db_with_records(tmp_path, _record("alpha", "staging"), _record("beta", "approved"))

    assert agents_cli.run(["status", "--root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "records     : 2" in out
    assert "2 dirs" in out
    assert "1 dir" in out
    assert "2 py files" in out
    assert "1 py file" in out


def test_status_without_db_reports_not_found(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _make_agent(tmp_path, "staging", "only_files")
    assert agents_cli.run(["status", "--root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "(no records)" in out
    assert "not found" in out


def test_list_filters_by_status_and_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _db_with_records(
        tmp_path,
        _record("alpha", "staging"),
        _record("beta", "approved"),
        _record("gamma", "quarantined"),
    )

    assert agents_cli.run(["list", "--root", str(tmp_path), "--status", "approved"]) == 0
    out = capsys.readouterr().out
    assert "beta" in out
    assert "alpha" not in out

    assert agents_cli.run(["list", "--root", str(tmp_path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert {row["agent_id"] for row in data} == {"alpha", "beta", "gamma"}


def test_gc_dry_run_keeps_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old = _make_agent(tmp_path, "staging", "old_agent")
    recent = _make_agent(tmp_path, "staging", "new_agent", age_days=RECENT)

    assert agents_cli.run(["gc", "--root", str(tmp_path), "--older-than", "7"]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out
    assert "old_agent" in out
    assert old.exists() and recent.exists()
    assert not (tmp_path / ".gc").exists()


def test_gc_apply_archives_only_old(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old = _make_agent(tmp_path, "staging", "old_agent")
    recent = _make_agent(tmp_path, "staging", "new_agent", age_days=RECENT)
    old_q = _make_agent(tmp_path, "quarantine", "old_quarantined")

    assert (
        agents_cli.run(
            ["gc", "--root", str(tmp_path), "--older-than", "7", "--include-quarantine", "--apply"]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "archived 2" in out
    assert not old.exists()
    assert not old_q.exists()
    assert recent.exists()

    manifests = list((tmp_path / ".gc").glob("*/manifest.json"))
    assert len(manifests) == 1
    manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
    assert set(manifest["agents"]) == {"old_agent", "old_quarantined"}


def test_gc_skips_hidden_dirs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    hidden = _make_agent(tmp_path, "staging", ".cache_like", age_days=OLD)
    assert agents_cli.run(["gc", "--root", str(tmp_path), "--older-than", "7", "--apply"]) == 0
    assert hidden.exists()
    assert not (tmp_path / ".gc").exists() or not any((tmp_path / ".gc").iterdir())


def test_main_wires_agents_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    import main as moon_main

    monkeypatch.setattr(moon_main, "_ensure_default_peer", lambda: None)
    monkeypatch.setattr(sys, "argv", ["moon", "agents", "status", "--root", str(tmp_path)])

    assert moon_main.main() == 0
    assert "agent factory:" in capsys.readouterr().out