"""Maintenance commands for the agent factory.

The factory builds specialist agents into ``data/agents/staging`` and records
them in ``data/agents/agent_factory.db``.  Nothing here promotes or disables
agents - that stays a reviewed, explicit action.  This module only:

  * shows what is staged/approved/quarantined (``status``, ``list``)
  * archives old staging/quarantine agents into a timestamped folder
    (``gc``, dry-run by default)
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

STAGES = ("staging", "approved", "quarantine")


def default_root() -> Path:
    """Data root: ``$MOON_AGENTS_DIR`` if set, else the repo's ``data/agents``."""
    env = os.environ.get("MOON_AGENTS_DIR")
    if env:
        return Path(env).expanduser()
    from app.agent_factory.store import data_root

    return data_root()


def _open_store(db_path: Path) -> Any | None:
    """Open the factory store, or return None when the DB does not exist yet."""
    if not db_path.exists():
        return None
    try:
        from app.agent_factory.store import AgentStore

        return AgentStore(db_path)
    except Exception as exc:  # pragma: no cover - corrupt/unreadable DB
        print(f"[MOON-AI] warning: cannot open agent DB {db_path}: {exc}", file=sys.stderr)
        return None


def _scan(stage: Path) -> tuple[int, int]:
    """Return (agent directories, generated .py files) under *stage*."""
    if not stage.is_dir():
        return 0, 0
    dirs = [p for p in stage.iterdir() if p.is_dir() and not p.name.startswith(".")]
    py = 0
    for path in stage.rglob("*.py"):
        if not any(part.startswith(".") for part in path.relative_to(stage).parts):
            py += 1
    return len(dirs), py


def _newest_mtime(directory: Path) -> float | None:
    newest: float | None = None
    for path in directory.rglob("*"):
        try:
            if path.is_file():
                mtime = path.stat().st_mtime
                newest = mtime if newest is None else max(newest, mtime)
        except OSError:
            continue
    return newest


def _counts(records: list[Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for rec in records:
        counts[rec.status] = counts.get(rec.status, 0) + 1
    return counts


def cmd_status(ns: argparse.Namespace) -> int:
    root = Path(ns.root).expanduser() if ns.root else default_root()
    db_path = Path(ns.db).expanduser() if ns.db else root / "agent_factory.db"
    store = _open_store(db_path)
    records = store.all() if store is not None else []

    print(f"agent factory: {root}")
    print(f"records     : {len(records)}")
    if records:
        for status in sorted(_counts(records)):
            print(f"  {status:<12}: {_counts(records)[status]}")
    else:
        print("  (no records)")

    for stage in STAGES:
        dirs, py = _scan(root / stage)
        print(
            f"{stage:<12}: {dirs:>4} dir{'s' if dirs != 1 else ''}, "
            f"{py:>4} py file{'s' if py != 1 else ''}"
        )

    print(f"db           : {db_path}" + ("" if store is not None else "  (not found)"))
    return 0


def cmd_list(ns: argparse.Namespace) -> int:
    root = Path(ns.root).expanduser() if ns.root else default_root()
    db_path = Path(ns.db).expanduser() if ns.db else root / "agent_factory.db"
    store = _open_store(db_path)
    records = store.all() if store is not None else []
    if ns.status:
        records = [r for r in records if r.status == ns.status]

    if ns.json:
        print(json.dumps([r.to_dict() for r in records], indent=2, default=str))
        return 0

    if not records:
        print("no agent factory records" + (f" for status {ns.status!r}" if ns.status else ""))
        return 0

    print(f"{'AGENT':<40} {'VERSION':<10} {'STATUS':<12} {'STAGE':<12} {'RISK':<8} UPDATED")
    print("-" * 92)
    for rec in sorted(records, key=lambda r: (r.status, r.agent_id)):
        print(
            f"{rec.agent_id[:40]:<40} {rec.version[:10]:<10} {rec.status:<12} "
            f"{rec.stage:<12} {rec.risk_level[:8]:<8} {rec.updated_at or '-'}"
        )
    return 0


def cmd_gc(ns: argparse.Namespace) -> int:
    root = Path(ns.root).expanduser() if ns.root else default_root()
    cutoff = time.time() - max(0, ns.older_than) * 86400
    stages = list(STAGES) if ns.include_quarantine else ["staging"]

    planned: list[tuple[Path, float | None]] = []
    for stage in stages:
        stage_dir = root / stage
        if not stage_dir.is_dir():
            continue
        for child in sorted(stage_dir.iterdir()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            newest = _newest_mtime(child)
            if newest is None or newest >= cutoff:
                continue
            planned.append((child, newest))

    if not planned:
        print(f"gc: nothing to archive (cutoff: agents older than {ns.older_than}d)")
        return 0

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    if not ns.apply:
        print(
            f"gc: {len(planned)} agent(s) older than {ns.older_than}d "
            f"(newest activity {min(t for _, t in planned if t is not None):.0f}) - DRY RUN, nothing moved."
        )
        for path, newest in planned:
            print(f"  - {path.name}  (last activity {time.strftime('%Y-%m-%d', time.gmtime(newest))})")
        print(f"re-run with --apply to archive into {root / '.gc' / stamp}/")
        return 0

    archive = root / ".gc" / stamp
    archive.mkdir(parents=True, exist_ok=True)
    moved: list[str] = []
    for path, _ in planned:
        dest = archive / path.name
        if dest.exists():
            dest = dest.with_name(f"{path.name}-{stamp}")
        shutil.move(str(path), str(dest))
        moved.append(path.name)
    (archive / "manifest.json").write_text(
        json.dumps(
            {
                "archived_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "older_than_days": ns.older_than,
                "stages": stages,
                "agents": moved,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"gc: archived {len(moved)} agent(s) to {archive}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="moon agents", description="Agent factory maintenance")
    sub = ap.add_subparsers(dest="agents_cmd", required=True)

    p_status = sub.add_parser("status", help="Show store and staging/approved/quarantine counts")
    p_status.add_argument("--root", default=None, help="Agent data root (default: data/agents)")
    p_status.add_argument("--db", default=None, help="Path to agent_factory.db (default: <root>/agent_factory.db)")

    p_list = sub.add_parser("list", help="List agent factory records")
    p_list.add_argument("--status", default=None, help="Filter by status (e.g. staging)")
    p_list.add_argument("--root", default=None, help="Agent data root (default: data/agents)")
    p_list.add_argument("--db", default=None, help="Path to agent_factory.db")
    p_list.add_argument("--json", action="store_true", help="Emit JSON")

    p_gc = sub.add_parser("gc", help="Archive staging/quarantine agents older than N days")
    p_gc.add_argument("--older-than", type=int, default=7, metavar="DAYS", help="Age threshold in days (default: 7)")
    p_gc.add_argument("--apply", action="store_true", help="Actually move old agents into <root>/.gc/<timestamp>/")
    p_gc.add_argument("--include-quarantine", action="store_true", help="Also consider quarantine/")
    p_gc.add_argument("--root", default=None, help="Agent data root (default: data/agents)")
    return ap


def run(argv: list[str] | None = None) -> int:
    """Entry point: ``moon agents <status|list|gc> ...``."""
    ns = build_parser().parse_args(argv)
    handlers = {
        "status": cmd_status,
        "list": cmd_list,
        "gc": cmd_gc,
    }
    return handlers[ns.agents_cmd](ns)


if __name__ == "__main__":
    raise SystemExit(run())