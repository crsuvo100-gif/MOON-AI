import shutil
import sqlite3
from pathlib import Path

import pytest

from app.runtime.backup import restore


@pytest.fixture(autouse=True)
def _snapshot_opt_in(monkeypatch):
    """Existing backup tests opt in explicitly; the default is disabled."""
    monkeypatch.setenv("SNAPSHOTS_ENABLED", "1")
    _clear_settings_cache()


def _clear_settings_cache():
    """get_settings() is lru_cached; tests must drop it before changing env/patches."""
    from app.config.settings import get_settings

    get_settings.cache_clear()


def _disable_snapshots(monkeypatch):
    import app.config.settings as settings_module

    monkeypatch.setattr(
        settings_module,
        "get_settings",
        lambda: settings_module.Settings(snapshots_enabled=False),
    )


def _make_sqlite(path: Path, user_version: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.execute(f"PRAGMA user_version = {user_version}")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY)")
        conn.execute("INSERT OR REPLACE INTO schema_version VALUES (?)", (user_version,))
        conn.commit()
    finally:
        conn.close()


def _open_hot_sqlite(path: Path, user_version: int) -> sqlite3.Connection:
    """Open a store with a hot WAL and keep it checkpoint-free.

    The caller must keep the connection open while backing up; closing the last
    connection checkpoints and removes the WAL, which would hide the case.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA wal_autocheckpoint=0")
    conn.execute(f"PRAGMA user_version = {user_version}")
    conn.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, note TEXT)")
    return conn


def test_restore_preserves_existing_files_without_confirmation(tmp_path):
    snapshot = tmp_path / "snapshot"
    source = snapshot / "data" / "agents" / "settings.json"
    source.parent.mkdir(parents=True)
    source.write_text("snapshot", encoding="utf-8")
    root = tmp_path / "project"
    target = root / "data" / "agents" / "settings.json"
    target.parent.mkdir(parents=True)
    target.write_text("live", encoding="utf-8")

    with pytest.raises(PermissionError, match="overwrite existing runtime files"):
        restore(snapshot, root)
    assert target.read_text(encoding="utf-8") == "live"

    restored = restore(snapshot, root, confirmed=True)
    assert "data" in restored
    assert target.read_text(encoding="utf-8") == "snapshot"


def test_restore_creates_new_files_without_overwrite_confirmation(tmp_path):
    snapshot = tmp_path / "snapshot"
    source = snapshot / "voices" / "voice.json"
    source.parent.mkdir(parents=True)
    source.write_text("new", encoding="utf-8")
    root = tmp_path / "project"

    restored = restore(snapshot, root)
    assert "voices" in restored
    assert (root / "voices" / "voice.json").read_text(encoding="utf-8") == "new"


def test_restore_rejects_snapshot_symlinks(tmp_path):
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "private.txt").write_text("private", encoding="utf-8")
    try:
        (snapshot / "data").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks are unavailable")

    with pytest.raises(ValueError, match="symbolic link"):
        restore(snapshot, tmp_path / "project")


def test_backup_collision_never_overwrites_existing_snapshot(tmp_path, monkeypatch):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    source = root / "data" / "state.json"
    source.parent.mkdir(parents=True)
    source.write_text("original", encoding="utf-8")
    monkeypatch.setattr(backup_module, "_project_root", lambda: root)
    monkeypatch.setattr(backup_module, "_snapshot_name", lambda: "fixed-name")

    first = backup_module.backup(tmp_path / "backups")
    existing = (first / "data" / "state.json").read_text(encoding="utf-8")
    source.write_text("changed", encoding="utf-8")
    with pytest.raises(FileExistsError, match="already exists"):
        backup_module.backup(tmp_path / "backups")
    assert (first / "data" / "state.json").read_text(encoding="utf-8") == existing


def test_failed_backup_copy_leaves_no_visible_partial_snapshot(tmp_path, monkeypatch):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    (root / "data").mkdir(parents=True)
    monkeypatch.setattr(backup_module, "_project_root", lambda: root)
    monkeypatch.setattr(backup_module, "_snapshot_name", lambda: "failed-copy")
    monkeypatch.setattr(
        backup_module.shutil,
        "copytree",
        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("copy failed")),
    )

    backup_root = tmp_path / "backups"
    with pytest.raises(OSError, match="copy failed"):
        backup_module.backup(backup_root)
    assert not (backup_root / "failed-copy").exists()
    assert not list(backup_root.glob(".moon-backup-*"))


def test_restore_cli_passes_explicit_overwrite_confirmation(monkeypatch, tmp_path):
    import app.runtime.backup
    import main
    import moon.__main__ as moon_cli

    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    captured = {}

    def fake_restore(path, *, confirmed=False):
        captured["path"] = path
        captured["confirmed"] = confirmed
        return []

    monkeypatch.setattr(app.runtime.backup, "restore", fake_restore)
    assert main._cmd_restore(snapshot, confirm_overwrite=False) == 0
    assert captured == {"path": snapshot, "confirmed": False}
    assert main._cmd_restore(snapshot, confirm_overwrite=True) == 0
    assert captured == {"path": snapshot, "confirmed": True}

    args = moon_cli._build_parser().parse_args(["restore", str(snapshot), "--confirm-overwrite"])
    assert args.confirm_overwrite is True


def test_backup_records_ori_state_sqlite_and_its_schema_version(tmp_path, monkeypatch):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    _make_sqlite(root / ".ori" / "state.sqlite", 7)
    monkeypatch.setattr(backup_module, "_project_root", lambda: root)
    monkeypatch.setattr(backup_module, "_snapshot_name", lambda: "ori-state")

    snapshot = backup_module.backup(tmp_path / "backups")

    assert (snapshot / ".ori" / "state.sqlite").is_file()
    manifest = (snapshot / "BACKUP_MANIFEST.txt").read_text(encoding="utf-8")
    assert "sqlite\t.ori/state.sqlite\t7\t7" in manifest


def test_restore_warns_when_snapshot_schema_is_newer_than_live(tmp_path, capsys):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    _make_sqlite(root / ".ori" / "state.sqlite", 3)
    snapshot = tmp_path / "snapshot"
    _make_sqlite(snapshot / ".ori" / "state.sqlite", 9)
    (snapshot / "BACKUP_MANIFEST.txt").write_text(
        "MOON-AI runtime backup\nitems: 1\nsqlite\t.ori/state.sqlite\t9\t9\n",
        encoding="utf-8",
    )

    backup_module.restore(snapshot, root, confirmed=True)

    err = capsys.readouterr().err
    assert ".ori/state.sqlite" in err
    assert "schema_version=9" in err
    assert "newer than the live copy (3)" in err


def test_restore_silent_when_snapshot_matches_live_schema(tmp_path, capsys):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    _make_sqlite(root / ".ori" / "state.sqlite", 5)
    snapshot = tmp_path / "snapshot"
    _make_sqlite(snapshot / ".ori" / "state.sqlite", 5)
    (snapshot / "BACKUP_MANIFEST.txt").write_text(
        "MOON-AI runtime backup\nitems: 1\nsqlite\t.ori/state.sqlite\t5\t5\n",
        encoding="utf-8",
    )

    backup_module.restore(snapshot, root, confirmed=True)

    assert "WARNING" not in capsys.readouterr().err


def test_restore_old_manifest_without_sqlite_lines_does_not_warn(tmp_path, capsys):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    _make_sqlite(root / ".ori" / "state.sqlite", 1)
    snapshot = tmp_path / "snapshot"
    _make_sqlite(snapshot / ".ori" / "state.sqlite", 9)
    # Legacy snapshot written before schema versions were recorded.
    (snapshot / "BACKUP_MANIFEST.txt").write_text(
        "MOON-AI runtime backup\nitems: 2\nori/state.sqlite\n", encoding="utf-8"
    )

    backup_module.restore(snapshot, root, confirmed=True)

    assert "WARNING" not in capsys.readouterr().err
    assert (root / ".ori" / "state.sqlite").is_file()


def test_backup_survives_corrupt_sqlite_store(tmp_path, monkeypatch):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    (root / ".ori").mkdir(parents=True)
    (root / ".ori" / "state.sqlite").write_bytes(b"not a sqlite database")
    monkeypatch.setattr(backup_module, "_project_root", lambda: root)
    monkeypatch.setattr(backup_module, "_snapshot_name", lambda: "corrupt")

    snapshot = backup_module.backup(tmp_path / "backups")

    assert (snapshot / ".ori" / "state.sqlite").is_file()
    manifest = (snapshot / "BACKUP_MANIFEST.txt").read_text(encoding="utf-8")
    assert "sqlite_schema_versions:" in manifest
    assert ".ori/state.sqlite" not in manifest.split("sqlite_schema_versions:")[1]


def test_restore_missing_snapshot_raises_file_not_found(tmp_path):
    import app.runtime.backup as backup_module

    with pytest.raises(FileNotFoundError, match="backup snapshot not found"):
        backup_module.restore(tmp_path / "nope", tmp_path / "project")


def test_backup_includes_committed_transactions_held_in_wal(tmp_path, monkeypatch):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    live = _open_hot_sqlite(root / ".ori" / "state.sqlite", 4)
    live.execute("INSERT INTO events (note) VALUES ('before-checkpoint')")
    live.commit()
    live.execute("INSERT INTO events (note) VALUES ('committed-in-wal')")
    live.commit()
    monkeypatch.setattr(backup_module, "_project_root", lambda: root)
    monkeypatch.setattr(backup_module, "_snapshot_name", lambda: "hot-wal")
    try:
        snapshot = backup_module.backup(tmp_path / "backups")

        # Single consistent file: no sidecars to replay on restore.
        assert not (snapshot / ".ori" / "state.sqlite-wal").exists()
        assert not (snapshot / ".ori" / "state.sqlite-shm").exists()

        conn = sqlite3.connect(snapshot / ".ori" / "state.sqlite")
        try:
            notes = {row[0] for row in conn.execute("SELECT note FROM events")}
        finally:
            conn.close()
        assert notes == {"before-checkpoint", "committed-in-wal"}

        manifest = (snapshot / "BACKUP_MANIFEST.txt").read_text(encoding="utf-8")
        assert "sqlite\t.ori/state.sqlite\t4\t-" in manifest
    finally:
        live.close()


def test_restore_discards_stale_live_wal_and_says_so(tmp_path, capsys):
    import app.runtime.backup as backup_module

    live_dir = tmp_path / "live"
    live_conn = _open_hot_sqlite(live_dir / ".ori" / "state.sqlite", 2)
    live_conn.execute("INSERT INTO events (note) VALUES ('written-after-snapshot')")
    live_conn.commit()

    root = tmp_path / "project"
    (root / ".ori").mkdir(parents=True)
    for name in (".ori/state.sqlite", ".ori/state.sqlite-wal", ".ori/state.sqlite-shm"):
        shutil.copy2(live_dir / name, root / name)

    snapshot = tmp_path / "snapshot"
    _make_sqlite(snapshot / ".ori" / "state.sqlite", 2)
    (snapshot / "BACKUP_MANIFEST.txt").write_text(
        "MOON-AI runtime backup\nitems: 1\nsqlite\t.ori/state.sqlite\t2\t-\n",
        encoding="utf-8",
    )
    try:
        backup_module.restore(snapshot, root, confirmed=True)
    finally:
        live_conn.close()

    err = capsys.readouterr().err
    assert "frames written after the snapshot" in err
    assert not (root / ".ori" / "state.sqlite-wal").exists()
    assert not (root / ".ori" / "state.sqlite-shm").exists()

    conn = sqlite3.connect(root / ".ori" / "state.sqlite")
    try:
        tables = {
            row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    finally:
        conn.close()
    assert "events" not in tables  # the snapshot's clean store, not the live WAL


def test_restore_warns_when_table_version_ahead_but_user_version_matches(tmp_path, capsys):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    _make_sqlite(root / ".ori" / "state.sqlite", 5)
    snapshot = tmp_path / "snapshot"
    _make_sqlite(snapshot / ".ori" / "state.sqlite", 5)
    # Same user_version, but the snapshot's schema table is ahead.
    (snapshot / "BACKUP_MANIFEST.txt").write_text(
        "MOON-AI runtime backup\nitems: 1\nsqlite\t.ori/state.sqlite\t5\t9\n",
        encoding="utf-8",
    )

    backup_module.restore(snapshot, root, confirmed=True)

    err = capsys.readouterr().err
    assert "schema_version=9" in err
    assert "newer than the live copy (5)" in err


def test_backup_manifest_records_versions_for_executions_db(tmp_path, monkeypatch):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    _make_sqlite(root / ".ori" / "state.sqlite", 2)
    _make_sqlite(root / "data" / "executions.db", 3)
    monkeypatch.setattr(backup_module, "_project_root", lambda: root)
    monkeypatch.setattr(backup_module, "_snapshot_name", lambda: "executions-db")

    snapshot = backup_module.backup(tmp_path / "backups")
    versions = (
        (snapshot / "BACKUP_MANIFEST.txt")
        .read_text(encoding="utf-8")
        .split("sqlite_schema_versions:")[1]
    )

    assert ".ori/state.sqlite" in versions
    assert "data/executions.db" in versions


def test_backup_manifest_tracks_arbitrary_sqlite_stores(tmp_path, monkeypatch):
    import app.runtime.backup as backup_module

    root = tmp_path / "project"
    _make_sqlite(root / "data" / "scratch.db", 4)
    _make_sqlite(root / "data" / "nested" / "cache.sqlite", 5)
    monkeypatch.setattr(backup_module, "_project_root", lambda: root)
    monkeypatch.setattr(backup_module, "_snapshot_name", lambda: "scratch")

    snapshot = backup_module.backup(tmp_path / "backups")
    versions = (
        (snapshot / "BACKUP_MANIFEST.txt")
        .read_text(encoding="utf-8")
        .split("sqlite_schema_versions:")[1]
    )

    assert "data/scratch.db" in versions
    assert "data/nested/cache.sqlite" in versions


def test_backup_disabled_by_default(tmp_path, monkeypatch):
    import app.runtime.backup as backup_module

    _disable_snapshots(monkeypatch)
    with pytest.raises(RuntimeError, match="disabled"):
        backup_module.backup(tmp_path / "backups")
    assert not (tmp_path / "backups").exists()


def test_backup_cli_exits_when_disabled(monkeypatch, capsys):
    import main

    _disable_snapshots(monkeypatch)
    assert main._cmd_backup() == 2
    out = capsys.readouterr().out
    assert "disabled" in out
    assert "SNAPSHOTS_ENABLED=1" in out
