#!/usr/bin/env python3
"""SQLite backup and manifest tool for MOON-AI.

Creates timestamped copies of every SQLite file in the data/ and .ori/ trees
using the SQLite online-backup API (safe against a running server), verifies
each copy with PRAGMA integrity_check, and records a manifest with SHA-256
digests and per-table row counts.

Usage:
    .venv/bin/python scripts/db_backup.py backup [--out backups] [--root .]
    .venv/bin/python scripts/db_backup.py list [--out backups]
    .venv/bin/python scripts/db_backup.py verify [--out backups] [--latest]

Nothing here modifies a live database: reads go through the backup API,
writes go only into the backup directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

from db_version import read_schema_version

DEFAULT_SOURCES = ["data/executions.db", ".ori/state.sqlite"]
DEFAULT_OUT = "backups"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot(src: Path, dst: Path) -> dict:
    """Copy via the online backup API and return integrity + row counts."""
    if dst.exists():
        dst.unlink()
    with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as s, sqlite3.connect(dst) as d:
        s.backup(d)
    with sqlite3.connect(dst) as c:
        integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
        tables = {
            name: c.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            for (name,) in c.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        }
    return {
        "path": str(src),
        "size_bytes": dst.stat().st_size,
        "sha256": sha256(dst),
        "integrity_check": integrity,
        "tables": tables,
    }


def discover(root: Path, explicit: list[str] | None) -> list[Path]:
    if explicit:
        return [root / p for p in explicit]
    found: list[Path] = []
    for pattern in ("*.sqlite", "*.sqlite3", "*.db"):
        for base in ("data", ".ori"):
            found.extend(sorted((root / base).glob(pattern)))
    return [p for p in dict.fromkeys(found) if p.is_file()]


def cmd_backup(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    out = root / args.out
    out.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    target = out / ts
    target.mkdir(parents=True, exist_ok=True)

    sources = discover(root, args.source)
    if not sources:
        print("no sqlite files found; nothing to back up")
        return 2

    manifest: dict = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "root": str(root),
        "backup_dir": str(target),
        "databases": [],
    }
    ok = True
    for src in sources:
        if not src.exists():
            print(f"MISSING  {src}")
            ok = False
            continue
        dst = target / (str(src.relative_to(root)).replace("/", "__") + ".sqlite")
        try:
            info = snapshot(src, dst)
        except Exception as exc:  # noqa: BLE001 - report and continue
            print(f"FAILED   {src}: {exc}")
            ok = False
            continue
        info["source"] = str(src)
        info["backup_file"] = dst.name
        info["schema_version"] = read_schema_version(src)
        manifest["databases"].append(info)
        flag = "OK" if info["integrity_check"] == "ok" else "CORRUPT"
        print(
            f"{flag:8}  {src} -> {dst.name} "
            f"({info['size_bytes']} bytes, {sum(info['tables'].values())} rows, "
            f"schema v{info['schema_version'] if info['schema_version'] is not None else 'unknown'})"
        )

    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"\nmanifest: {target / 'manifest.json'}")
    print("RESULT:", "PASS" if ok and all(d["integrity_check"] == "ok" for d in manifest["databases"]) else "FAIL")
    return 0 if ok else 1


def cmd_list(args: argparse.Namespace) -> int:
    out = Path(args.out)
    dirs = sorted(p for p in out.iterdir() if p.is_dir()) if out.exists() else []
    if not dirs:
        print("no backups yet")
        return 1
    for d in dirs[-5:]:
        m = d / "manifest.json"
        if not m.exists():
            continue
        data = json.loads(m.read_text())
        print(d.name, data["generated_at"], f"{len(data['databases'])} db(s)")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    out = Path(args.out)
    target = (sorted(p for p in out.iterdir() if p.is_dir()) if out.exists() else [])[-1]
    if args.latest is not None:
        target = Path(args.latest)
    mpath = target / "manifest.json"
    if not mpath.exists():
        print(f"no manifest in {target}")
        return 1
    manifest = json.loads(mpath.read_text())
    ok = True
    for db in manifest["databases"]:
        # backup dir layout: manifest lives in the backup dir next to copies
        candidates = list(target.glob(db.get("backup_file") or (db["path"].replace("/", "__") + "*.sqlite")))
        if not candidates:
            print(f"MISSING  {db['path']}")
            ok = False
            continue
        digest = sha256(candidates[0])
        good = digest == db["sha256"]
        ok &= good
        print(f"{'OK' if good else 'MISMATCH'}  {db['path']}")
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("backup")
    b.add_argument("--out", default=DEFAULT_OUT)
    b.add_argument("--root", default=".")
    b.add_argument("--source", action="append", default=None, help="explicit source (repeatable); overrides discovery")
    b.set_defaults(func=cmd_backup)

    list_parser = sub.add_parser("list")
    list_parser.add_argument("--out", default=DEFAULT_OUT)
    list_parser.set_defaults(func=cmd_list)

    v = sub.add_parser("verify")
    v.add_argument("--out", default=DEFAULT_OUT)
    v.add_argument("--latest", default=None)
    v.set_defaults(func=cmd_verify)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())