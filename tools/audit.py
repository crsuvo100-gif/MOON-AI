"""Append-only audit log with a SHA-256 hash chain.

Each line is a JSON object containing the previous line's hash, so silent
deletion or editing of the middle of the log breaks verification. The log is
evidence, not a security boundary: write it to a location the operator controls
and ship/offload it on a schedule.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GENESIS = "0" * 64


class AuditError(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _canonical(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(prev_hash: str, payload: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(payload).encode("utf-8") + prev_hash.encode("utf-8")).hexdigest()


def _read_lines(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    records: list[dict[str, Any]] = []
    for number, line in enumerate(lines, start=1):
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise AuditError(f"{path}:{number} is not valid JSON: {exc}") from exc
    return records


def append(entry: dict[str, Any], log_path: str | Path) -> dict[str, Any]:
    """Append one entry, returning the stored record with its hash."""
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a", encoding="utf-8") as handle:
        try:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        except ImportError:  # pragma: no cover - non-POSIX
            pass

        existing = _read_lines(path)
        for index, record in enumerate(existing, start=1):
            expected = record.get("hash")
            if not expected:
                raise AuditError(f"{path}:{index} is missing a hash")
            recomputed = _hash(record.get("prev_hash", GENESIS), {
                key: value for key, value in record.items() if key != "hash"
            })
            if recomputed != expected:
                raise AuditError(f"{path}:{index} hash mismatch; refusing to append (log may be tampered)")

        prev_hash = existing[-1]["hash"] if existing else GENESIS
        payload = {
            "ts_utc": _now(),
            "seq": len(existing) + 1,
            **entry,
            "prev_hash": prev_hash,
        }
        digest = _hash(prev_hash, payload)
        stored = {**payload, "hash": digest}

        handle.write(json.dumps(stored, sort_keys=True, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
        return stored


def read_entries(log_path: str | Path) -> list[dict[str, Any]]:
    return _read_lines(Path(log_path))


def verify(log_path: str | Path) -> tuple[bool, list[str]]:
    path = Path(log_path)
    if not path.exists():
        return True, []
    errors: list[str] = []
    previous = GENESIS
    for number, line in enumerate(
        (line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()), start=1
    ):
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {number}: invalid JSON: {exc}")
            continue
        if record.get("prev_hash") != previous:
            errors.append(f"line {number}: prev_hash does not match the previous record")
            break
        stored_hash = record.get("hash")
        recomputed = _hash(record.get("prev_hash", GENESIS), {
            key: value for key, value in record.items() if key != "hash"
        })
        if stored_hash != recomputed:
            errors.append(f"line {number}: hash mismatch")
            break
        if record.get("seq") != number:
            errors.append(f"line {number}: seq mismatch ({record.get('seq')})")
            break
        previous = stored_hash
    return not errors, errors


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in {"-h", "--help"}:
        print("usage: audit.py verify [LOG]")
        print("       audit.py record --entry FILE.json   (append a prepared entry)")
        return 0 if argv else 2

    log_path = Path(argv[1]) if len(argv) > 1 and not argv[1].startswith("-") else Path("audit/audit.log.jsonl")

    if argv[0] == "verify":
        ok, errors = verify(log_path)
        print(f"log: {log_path}")
        print(f"valid: {ok}" + (f" ({len(errors)} error(s))" if errors else ""))
        for error in errors:
            print(f"  {error}", file=sys.stderr)
        return 0 if ok else 1

    if argv[0] == "record":
        if "--entry" not in argv:
            print("record requires --entry FILE.json", file=sys.stderr)
            return 2
        entry_path = Path(argv[argv.index("--entry") + 1])
        entry = json.loads(entry_path.read_text(encoding="utf-8"))
        if not isinstance(entry, dict):
            print("--entry must contain a JSON object", file=sys.stderr)
            return 2
        stored = append(entry, log_path)
        print(json.dumps(stored, indent=2, ensure_ascii=False))
        return 0

    print(f"unknown command: {argv[0]}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())