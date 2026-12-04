#!/usr/bin/env python3
"""Schema-version bookkeeping for the MOON-AI SQLite state stores.

``data/executions.db`` and ``.ori/state.sqlite`` hold application data but carry
no marker for the schema shape they were created with, so a restore cannot tell
"same data, older schema" from "same data, new schema". This adds a small
``schema_version`` table next to the existing tables and records which version
a store is at.

``check`` is read-only. ``stamp`` writes -- and only to an explicit ``--db`` path,
so it cannot be pointed at the live tree by accident; add ``--allow-live`` when
you really mean it, and only after a backup (reports/db_restore_drill.md).

Usage:
    .venv/bin/python scripts/db_version.py check
    .venv/bin/python scripts/db_version.py stamp --db data/executions.db
"""

from __future__ import annotations

import argparse
import sqlite3
import time
from pathlib import Path

SCHEMA_VERSION = 1
REPO_ROOT = Path(__file__).resolve().parent.parent
LIVE_SOURCES = (REPO_ROOT / "data/executions.db", REPO_ROOT / ".ori/state.sqlite")
TABLE_DDL = (
    "CREATE TABLE IF NOT EXISTS schema_version ("
    " version INTEGER PRIMARY KEY, applied_at REAL NOT NULL)"
)


def read_schema_version(path: Path) -> int | None:
    """Return the highest recorded version, or None when the table is absent."""
    try:
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as c:
            row = c.execute("SELECT MAX(version) FROM schema_version").fetchone()
    except sqlite3.OperationalError:
        return None
    if row is None or row[0] is None:
        return None
    return int(row[0])


def ensure_schema_version(path: Path, version: int = SCHEMA_VERSION) -> int:
    """Create the version table if needed and record ``version``; never downgrade.

    Returns the version in force afterwards.
    """
    with sqlite3.connect(path) as c:
        c.execute(TABLE_DDL)
        existing = c.execute("SELECT MAX(version) FROM schema_version").fetchone()[0]
        if existing is None:
            c.execute("INSERT INTO schema_version VALUES (?, ?)", (version, time.time()))
            return version
        return int(existing)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")

    st = sub.add_parser("stamp")
    st.add_argument("--db", required=True, help="single database file to stamp")
    st.add_argument("--version", type=int, default=SCHEMA_VERSION)
    st.add_argument(
        "--allow-live",
        action="store_true",
        help="permit stamping the repo's live state databases (back up first)",
    )
    args = ap.parse_args()

    if args.cmd == "check":
        ok = True
        for live in LIVE_SOURCES:
            path = Path(live)
            if not path.exists():
                print(f"MISSING  {path}")
                ok = False
                continue
            version = read_schema_version(path)
            good = version == SCHEMA_VERSION
            ok &= good
            print(f"{'OK' if good else 'MISSING'}  {path} (schema_version={version}, expected {SCHEMA_VERSION})")
        print("RESULT:", "PASS" if ok else "FAIL")
        return 0 if ok else 1

    db = Path(args.db).resolve()
    if any(db == Path(live).resolve() for live in LIVE_SOURCES) and not args.allow_live:
        print(f"REFUSED: {db} is a live state database; re-run with --allow-live after a backup")
        return 2
    version = ensure_schema_version(db, args.version)
    print(f"OK  {db} -> schema_version={version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())