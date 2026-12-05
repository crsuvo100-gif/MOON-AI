"""Offline loader for the MOON tool registry catalogue.

The catalogue is generated from the source workbook by
``tools/scripts/ingest_registry.py``. This module loads it without network
access, reports any validation failures, and exposes read-only queries.

Contract: records are reference data. Nothing here installs or runs a tool.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

DEFAULT_ROOT = Path(__file__).resolve().parent
REPORT_FILE = "_validation_report.json"
INDEX_FILE = "index.json"


@dataclass
class Catalog:
    root: Path
    index: dict[str, Any] = field(default_factory=dict)
    records: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    @property
    def counts(self) -> dict[str, int]:
        return dict(self.index.get("counts", {}))

    @property
    def total(self) -> int:
        return sum(len(items) for items in self.records.values())

    @property
    def policy(self) -> dict[str, Any]:
        return dict(self.index.get("policy", {}))

    def is_valid(self) -> bool:
        return not self.errors

    def by_kind(self, kind: str) -> list[dict[str, Any]]:
        return list(self.records.get(kind, []))

    def get(self, record_id: str) -> dict[str, Any] | None:
        for items in self.records.values():
            for record in items:
                if record.get("id") == record_id:
                    return record
        return None

    def search(self, query: str) -> list[dict[str, Any]]:
        needle = query.strip().lower()
        if not needle:
            return []
        hits: list[dict[str, Any]] = []
        for items in self.records.values():
            for record in items:
                haystack = " ".join(
                    str(value) for value in record.values() if isinstance(value, (str, int, bool))
                ).lower()
                if needle in haystack:
                    hits.append(record)
        return hits

    def iter_records(self) -> Iterator[tuple[str, dict[str, Any]]]:
        for kind, items in self.records.items():
            for record in items:
                yield kind, record

    def to_dict(self) -> dict[str, Any]:
        return {
            "root": str(self.root),
            "counts": self.counts,
            "total": self.total,
            "valid": self.is_valid(),
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "policy": self.policy,
        }


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def load_catalog(root: str | Path = DEFAULT_ROOT) -> Catalog:
    root = Path(root)
    errors: list[str] = []
    warnings: list[str] = []

    index = _load_json(root / INDEX_FILE)
    if index is None:
        return Catalog(root=root, errors=(f"missing or invalid {INDEX_FILE}",))

    records: dict[str, list[dict[str, Any]]] = {}
    for filename in sorted(index.get("files", {})):
        data = _load_json(root / filename)
        if data is None:
            errors.append(f"missing or invalid {filename}")
            continue
        if data.get("schema_version") != index.get("schema_version"):
            errors.append(f"{filename}: schema_version mismatch")
        items = data.get("records")
        if not isinstance(items, list):
            errors.append(f"{filename}: no records list")
            continue
        kind = data.get("kind")
        if not kind:
            errors.append(f"{filename}: missing kind")
            continue
        if len(items) != data.get("count"):
            errors.append(f"{filename}: count mismatch ({len(items)} != {data.get('count')})")
        records.setdefault(kind, []).extend(items)

    # Cross-record integrity checks.
    seen: dict[str, str] = {}
    for kind, items in records.items():
        for record in items:
            record_id = record.get("id")
            if not record_id:
                errors.append(f"{kind}: record without id")
                continue
            if record_id in seen:
                errors.append(f"duplicate id {record_id} in {seen[record_id]} and {kind}")
            seen[record_id] = kind
            if "deployable" in record and record.get("deployable") is not False:
                errors.append(f"{record_id}: deployable must be false in this reference catalogue")
            if record_id.startswith("rat-") and record.get("classification") != "awareness_or_defensive":
                errors.append(f"{record_id}: RAT record must be awareness_or_defensive")

    report = _load_json(root / REPORT_FILE) or {}
    report_errors = report.get("errors") or []
    report_warnings = report.get("warnings") or []
    if report.get("summary", {}).get("errors"):
        errors.append(f"validation report reports {report['summary']['errors']} error(s)")
    errors.extend(str(item) for item in report_errors if str(item) not in errors)
    warnings.extend(str(item) for item in report_warnings if str(item) not in warnings)

    return Catalog(
        root=root,
        index=index,
        records=records,
        errors=tuple(errors),
        warnings=tuple(warnings),
    )


def main(argv: list[str] | None = None) -> int:
    root = DEFAULT_ROOT
    if argv and argv[0] not in {"-h", "--help"}:
        root = Path(argv[0])
    catalog = load_catalog(root)
    print(f"catalog: {catalog.root}")
    print(f"records: {catalog.total} across {len(catalog.records)} kinds")
    for kind in sorted(catalog.counts):
        print(f"  {kind:22s} {catalog.counts[kind]}")
    print(f"valid:   {catalog.is_valid()}")
    for message in catalog.errors[:10]:
        print(f"  ERROR {message}", file=sys.stderr)
    for message in catalog.warnings[:5]:
        print(f"  WARN  {message}", file=sys.stderr)
    return 0 if catalog.is_valid() else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))