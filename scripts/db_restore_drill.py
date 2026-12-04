#!/usr/bin/env python3
"""Restore drill for MOON-AI database backups.

Restores each backup from a manifest into a throwaway directory, re-verifies
SHA-256, PRAGMA integrity_check and per-table row counts against the manifest,
and writes a report to reports/db_restore_drill.md.

The drill never writes to a live database; live hashes are captured before and
after purely to prove that.

Usage:
    .venv/bin/python scripts/db_restore_drill.py [--out backups] [--latest]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

from db_version import read_schema_version

LIVE = [Path(p) for p in ("data/executions.db", ".ori/state.sqlite")]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(path: Path) -> dict:
    with sqlite3.connect(path) as c:
        integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
        tables = {
            name: c.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            for (name,) in c.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        }
    return {
        "integrity_check": integrity,
        "tables": tables,
        "schema_version": read_schema_version(path),
        "sha256": sha256(path),
    }


def restore_copy(src: Path, dst: Path) -> None:
    """Simulate a real restore: write a fresh database file via the backup API."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as s, sqlite3.connect(dst) as d:
        s.backup(d)


def latest_backup(out: Path) -> Path:
    dirs = sorted(p for p in out.iterdir() if p.is_dir()) if out.exists() else []
    if not dirs:
        raise SystemExit(f"no backups under {out}")
    return dirs[-1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="backups")
    ap.add_argument("--latest", default=None)
    ap.add_argument("--report", default="reports/db_restore_drill.md")
    args = ap.parse_args()

    out = Path(args.out)
    target = Path(args.latest) if args.latest else latest_backup(out)
    manifest_path = target / "manifest.json"
    if not manifest_path.exists():
        print(f"no manifest in {target}")
        return 1
    manifest = json.loads(manifest_path.read_text())

    live_before = {str(p): (sha256(p) if p.exists() else None) for p in LIVE}
    rows, ok_all = [], True

    with tempfile.TemporaryDirectory(prefix="moon-restore-drill-") as tmp:
        tmpdir = Path(tmp)
        for db in manifest["databases"]:
            src_name = db.get("backup_file") or (db["path"].replace("/", "__") + ".sqlite")
            src = target / src_name
            dst = tmpdir / src_name
            try:
                if not src.exists():
                    raise FileNotFoundError(src)
                restore_copy(src, dst)
                got = fingerprint(dst)
                problems = []
                if got["sha256"] != db["sha256"]:
                    problems.append("sha256 mismatch")
                if got["integrity_check"] != "ok":
                    problems.append(f"integrity_check={got['integrity_check']}")
                if got["tables"] != db["tables"]:
                    problems.append(f"table mismatch {got['tables']} != {db['tables']}")
                expected_version = db.get("schema_version")
                if got.get("schema_version") != expected_version:
                    problems.append(
                        f"schema_version mismatch {got.get('schema_version')} != {expected_version}"
                    )
                ok = not problems
            except Exception as exc:  # noqa: BLE001
                ok, got, problems = False, {}, [str(exc)]

            ok_all &= ok
            rows.append(
                {
                    "source": db["path"],
                    "backup": src_name,
                    "ok": ok,
                    "problems": problems,
                    "rows": sum(got.get("tables", {}).values()),
                    "tables": got.get("tables", {}),
                    "schema_version": got.get("schema_version"),
                }
            )
            print(f"{'PASS' if ok else 'FAIL'}  {db['path']} -> {src_name} ({sum(got.get('tables', {}).values())} rows)")

    live_after = {str(p): (sha256(p) if p.exists() else None) for p in LIVE}
    untouched = live_before == live_after

    lines = [
        "# DB Restore Drill",
        "",
        f"- Date: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
        f"- Backup: `{target}` (manifest generated {manifest['generated_at']})",
        f"- Databases: {len(rows)}",
        f"- Result: **{'PASS' if ok_all else 'FAIL'}**",
        "",
        "| Source | Backup | Rows | Tables | Schema | Result |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        lines.append(
            f"| `{r['source']}` | `{r['backup']}` | {r['rows']} | `{r['tables']}` | "
            f"{r['schema_version']} | "
            f"{'PASS' if r['ok'] else 'FAIL: ' + '; '.join(r['problems'])} |"
        )
    live_status = "yes" if untouched else "NO — external writer observed"
    lines += [
        "",
        "## Live-database untouched check",
        "",
        f"- Live hashes unchanged before/after drill: **{live_status}**",
        "",
        "```json",
        json.dumps({"before": live_before, "after": live_after}, indent=2),
        "```",
        "",
        "Restore drills must be repeated after any schema change and before any migration.",
    ]
    report = Path(args.report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n")
    print(f"report: {report}")
    print(f"RESULT: {'PASS' if ok_all else 'FAIL'} (live untouched: {untouched})")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())