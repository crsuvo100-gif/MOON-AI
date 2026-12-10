"""Cross-platform backup & restore (spec 25).

Pure-Python, ``pathlib``-based implementation that replaces the bash
``scripts/backup.sh`` wrapper with the same behaviour portable to Linux,
macOS and Windows. It snapshots MOON-AI's runtime data (agents, knowledge, memory,
the ``agent_factory`` and ``executions`` sqlite DBs, the optional
``.ori/state.sqlite``, the optional ``moon_settings.json`` and the
capabilities/connections/voices trees when present) into a timestamped
archive directory. For each SQLite store the backup records its schema version
read-only, so restore can tell when a snapshot is newer than the live store.

Design rules (non-destructive):
- Never deletes project source files.
- Never overwrites real secrets (``.env`` is explicitly excluded from backups;
  operators back up ``.env`` themselves -- see README).
- Safe to run repeatedly; each run gets a fresh timestamped directory.
- Restore copies a snapshot back over the live ``data/`` tree.
"""

from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

# Directories/files under the project root that constitute runtime DATA.
# Source code, agents' *definitions* and config templates are version-controlled
# separately; this module only handles generated/runtime state.
DATA_DIRS = ["data", "capabilities", "connections", "voices"]
DATA_FILES = [
    "data/agents/agent_factory.db",
    "data/executions.db",
    "moon_settings.json",
    ".ori/state.sqlite",
]


def _project_root() -> Path:
    # This module lives in app/runtime; the project root is two levels up.
    return Path(__file__).resolve().parent.parent.parent


def _snapshot_name() -> str:
    return "moon_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")


SQLITE_SUFFIXES = (".sqlite", ".db")


def _schema_paths(root: Path) -> list[str]:
    """Relative paths of every SQLite store a snapshot/restore should track."""
    paths = [f for f in DATA_FILES if f.endswith(SQLITE_SUFFIXES)]
    for d in DATA_DIRS:
        base = root / d
        if not base.is_dir():
            continue
        for suffix in SQLITE_SUFFIXES:
            paths.extend(str(p.relative_to(root)) for p in base.rglob(f"*{suffix}"))
    # Dedupe while keeping order: DATA_FILES already lists the known stores.
    return list(dict.fromkeys(paths))


def _copy_bytes(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def _copy_sqlite_store(source: Path, destination: Path, relative: str) -> None:
    """Copy one SQLite store consistently into ``destination``.

    The sqlite3 backup API includes committed transactions still sitting in a
    hot ``-wal`` and produces a single self-contained database, so a snapshot
    needs no sidecars and a restore cannot replay stale frames over it. A file
    that is not a SQLite database at all is copied byte-for-byte and left out
    of the manifest's version list; a real database that stays locked raises
    instead of silently producing a stale snapshot.
    """
    if not source.is_file():
        return
    try:
        source_conn = sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    except sqlite3.Error:
        _copy_bytes(source, destination)
        return
    last_error: sqlite3.Error | None = None
    try:
        for attempt in range(3):
            try:
                destination.unlink(missing_ok=True)
                target = sqlite3.connect(destination)
                try:
                    source_conn.backup(target)
                finally:
                    target.close()
                return
            except sqlite3.DatabaseError as exc:
                if "not a database" in str(exc).lower():
                    _copy_bytes(source, destination)
                    return
                last_error = exc
                time.sleep(0.2 * (attempt + 1))
    finally:
        source_conn.close()
    raise RuntimeError(f"could not copy {relative} consistently: {last_error}")


def _sqlite_schema_versions(root: Path) -> dict[str, tuple[int, int | None]]:
    """Read-only schema versions for the SQLite stores under ``root``.

    Returns ``{relative_path: (user_version, max(schema_version) or None)}``.
    Opens every candidate read-only so a backup can never mutate live data
    (no journal rollback, no writes). A store with no WAL sidecar is opened
    immutable instead: a read-only connection in WAL mode can still create the
    ``-shm`` file it needs, and there is no hot WAL to miss in that case.
    Skips anything unreadable or not a SQLite file instead of failing the whole
    backup.
    """
    versions: dict[str, tuple[int, int | None]] = {}
    for relative in _schema_paths(root):
        candidate = root / relative
        if not candidate.is_file():
            continue
        uri = candidate.resolve().as_uri()
        sidecars = [Path(f"{candidate}{suffix}") for suffix in ("-wal", "-shm")]
        uri += "?mode=ro" if any(s.exists() for s in sidecars) else "?immutable=1"
        try:
            with sqlite3.connect(uri, uri=True) as conn:
                user_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
                try:
                    row = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
                except sqlite3.OperationalError:
                    row = None
                table_version = int(row[0]) if row and row[0] is not None else None
        except (sqlite3.Error, OSError):
            continue
        versions[relative] = (user_version, table_version)
    return versions


def _manifest_schema_versions(snapshot: Path) -> dict[str, tuple[int, int | None]]:
    """Parse the ``sqlite`` lines a previous backup wrote into its manifest."""
    manifest = snapshot / "BACKUP_MANIFEST.txt"
    if not manifest.is_file():
        return {}
    recorded: dict[str, tuple[int, int | None]] = {}
    for line in manifest.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split("\t")
        if len(parts) == 4 and parts[0] == "sqlite":
            recorded[parts[1]] = (int(parts[2]), None if parts[3] == "-" else int(parts[3]))
    return recorded


def _effective_version(pair: tuple[int | None, int | None]) -> int | None:
    """Higher of the recorded schema versions, or None when neither exists."""
    values = [value for value in pair if value is not None]
    return max(values) if values else None


def _warn_schema_drift(snapshot: Path, root: Path) -> None:
    """Warn when the snapshot's SQLite schema is newer than the live store.

    The manifest records both the ``user_version`` pragma and the
    ``schema_version`` table, so either one may be ahead; compare the higher of
    the two on each side. Read-only and non-blocking: the operator already
    chose to restore, so this only makes the direction of the drift visible.
    """
    recorded = _manifest_schema_versions(snapshot)
    if not recorded:
        return
    live = _sqlite_schema_versions(root)
    for relative, snapshot_pair in sorted(recorded.items()):
        snapshot_version = _effective_version(snapshot_pair)
        if snapshot_version is None:
            continue
        live_version = _effective_version(live.get(relative, (None, None)))
        if live_version is not None and snapshot_version <= live_version:
            continue
        print(
            f"WARNING: {relative}: snapshot schema_version={snapshot_version} is newer "
            f"than the live copy ({'absent' if live_version is None else live_version}); "
            "restore this onto a matching installation or migrate first.",
            file=sys.stderr,
        )


def backup(dest_root: Path | None = None) -> Path:
    """Create a timestamped backup of MOON-AI runtime data. Returns the backup dir.

    Snapshot creation is disabled by default (owner decision); opt in with
    SNAPSHOTS_ENABLED=1. Restore stays available without the flag.
    """
    from app.config.settings import get_settings

    if not get_settings().snapshots_enabled:
        raise RuntimeError(
            "snapshot creation is disabled (set SNAPSHOTS_ENABLED=1 to opt in)"
        )

    root = _project_root()
    dest_root = dest_root or (root / "backups")
    dest_root.mkdir(parents=True, exist_ok=True)
    dest = dest_root / _snapshot_name()
    if dest.exists():
        raise FileExistsError(f"backup snapshot already exists: {dest}")

    # Stage beside the final path so a failed copy never leaves a visible snapshot.
    with tempfile.TemporaryDirectory(prefix=".moon-backup-", dir=dest_root) as temporary:
        staged = Path(temporary)
        for d in DATA_DIRS:
            src = root / d
            if src.is_dir():
                shutil.copytree(src, staged / d, dirs_exist_ok=True)

        for f in DATA_FILES:
            src = root / f
            if src.is_file():
                (staged / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, staged / f)

        # Replace every SQLite store with a consistent copy: the bulk copies
        # above can miss committed transactions held in a hot WAL, and leaving
        # the old sidecars behind would let a stale WAL be replayed onto the
        # replacement file.
        for relative in _schema_paths(root):
            _copy_sqlite_store(root / relative, staged / relative, relative)

        captured = sorted(str(p.relative_to(staged)) for p in staged.rglob("*") if p.is_file())
        versions = _sqlite_schema_versions(staged)
        # The version probe must not leave sidecars behind either, so drop them
        # before the manifest is written and the snapshot is renamed into place.
        for relative in _schema_paths(root):
            for suffix in ("-wal", "-shm"):
                (staged / f"{relative}{suffix}").unlink(missing_ok=True)
        manifest_lines = [
            "MOON-AI runtime backup",
            f"created: {datetime.now().isoformat()}",
            f"source_root: {root}",
            f"items: {len(captured)}",
            *captured,
            "sqlite_schema_versions:",
            *(
                f"sqlite\t{relative}\t{versions[relative][0]}\t"
                f"{versions[relative][1] if versions[relative][1] is not None else '-'}"
                for relative in sorted(versions)
            ),
        ]
        (staged / "BACKUP_MANIFEST.txt").write_text(
            "\n".join(manifest_lines) + "\n", encoding="utf-8"
        )
        if dest.exists():
            raise FileExistsError(f"backup snapshot already exists: {dest}")
        staged.rename(dest)
    return dest


def restore(snapshot: Path, root: Path | None = None, *, confirmed: bool = False) -> list[str]:
    """Merge a snapshot into runtime data; replacing existing files needs confirmation.

    Overlays snapshot files onto the live tree (snapshot wins where both exist,
    files added after the snapshot survive); ``.ori/state.sqlite`` is included, and
    a snapshot whose SQLite schema is newer than the live store warns before writing.
    SQLite stores in the snapshot are consistent single-file copies (hot WAL
    included), and restoring one drops stale live sidecars when confirmed so the
    next open cannot replay frames written for the replaced database.
    """
    root = Path(root or _project_root()).resolve()
    snapshot = Path(snapshot).resolve()
    if not snapshot.is_dir():
        raise FileNotFoundError(f"backup snapshot not found: {snapshot}")

    sources: list[tuple[Path, Path]] = []
    directories: list[tuple[str, Path, Path]] = []
    conflicts: list[str] = []
    seen: set[Path] = set()

    def add_source(src: Path, relative: Path) -> None:
        if src.is_symlink():
            raise ValueError(f"backup contains a symbolic link: {src}")
        if not src.is_file():
            return
        destination = root / relative
        resolved_destination = destination.resolve()
        if resolved_destination != root and root not in resolved_destination.parents:
            raise ValueError(f"restore path escapes project root: {relative}")
        if destination in seen:
            return
        seen.add(destination)
        if destination.exists():
            if not destination.is_file():
                raise FileExistsError(f"restore target is not a regular file: {destination}")
            conflicts.append(str(relative))
        sources.append((src, destination))

    for d in DATA_DIRS:
        src_dir = snapshot / d
        if src_dir.is_symlink():
            raise ValueError(f"backup contains a symbolic link: {src_dir}")
        if not src_dir.is_dir():
            continue
        destination_dir = root / d
        resolved_dir = destination_dir.resolve()
        if resolved_dir != root and root not in resolved_dir.parents:
            raise ValueError(f"restore directory escapes project root: {d}")
        if destination_dir.exists() and not destination_dir.is_dir():
            raise FileExistsError(f"restore target is not a directory: {destination_dir}")
        directories.append((d, src_dir, destination_dir))
        for src in src_dir.rglob("*"):
            relative = src.relative_to(snapshot)
            if src.is_symlink():
                raise ValueError(f"backup contains a symbolic link: {src}")
            destination = root / relative
            if destination.exists() and not src.is_dir() and not destination.is_file():
                raise FileExistsError(f"restore target is not a regular file: {destination}")
            if src.is_file():
                add_source(src, relative)

    for f in DATA_FILES:
        for suffix in ("", "-wal", "-shm"):
            relative = Path(f"{f}{suffix}")
            src = snapshot / relative
            if src.is_symlink():
                raise ValueError(f"backup contains a symbolic link: {src}")
            if src.is_file():
                add_source(src, relative)

    if conflicts and confirmed is not True:
        raise PermissionError(
            "restore would overwrite existing runtime files; rerun with confirmed=True "
            f"after reviewing: {', '.join(conflicts[:10])}"
        )

    _warn_schema_drift(snapshot, root)

    restored: list[str] = []
    for d, src_dir, destination_dir in directories:
        shutil.copytree(src_dir, destination_dir, dirs_exist_ok=True)
        restored.append(d)
    for src, destination in sources:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, destination)
        relative_str = str(destination.relative_to(root))
        if relative_str not in restored:
            restored.append(relative_str)
        if confirmed and destination.suffix in (".sqlite", ".db"):
            # A restored store must not keep a WAL written for the old file:
            # its frames belong to the database we just replaced. Sidecars are
            # derived state, not independent data, so dropping them is safe;
            # say so rather than letting the next open replay stale frames.
            for suffix in ("-wal", "-shm"):
                snapshot_side = Path(f"{src}{suffix}")
                live_side = Path(f"{destination}{suffix}")
                if snapshot_side.exists() or not live_side.exists():
                    continue
                live_side.unlink()
                print(
                    f"NOTE: removed stale {relative_str}{suffix} from the live tree; "
                    "frames written after the snapshot are not part of this restore.",
                    file=sys.stderr,
                )
    return restored


def _cli() -> int:
    ap = argparse.ArgumentParser(
        description="MOON-AI runtime backup/restore (Python, cross-platform)"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("backup", help="Snapshot runtime data into backups/")
    rp = sub.add_parser("restore", help="Restore a snapshot over live data")
    rp.add_argument("snapshot", help="Path to a backups/moon_<timestamp> directory")
    rp.add_argument(
        "--confirm-overwrite",
        action="store_true",
        help="Allow replacing existing runtime files after reviewing the snapshot",
    )
    args = ap.parse_args()
    if args.cmd == "backup":
        d = backup()
        print(f"BACKUP COMPLETE -> {d}")
        return 0
    if args.cmd == "restore":
        restored = restore(Path(args.snapshot), confirmed=args.confirm_overwrite)
        print(f"RESTORE COMPLETE -> restored: {', '.join(restored) or 'nothing'}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(_cli())
