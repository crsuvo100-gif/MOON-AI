#!/usr/bin/env python3
"""Build and verify the offline tool catalogue from the source workbook.

Default mode regenerates the catalogue into a temporary directory and compares
it with the committed catalogue, so the build proves reproducibility without
touching the repository. ``--write`` replaces the committed catalogue files
with the freshly generated ones (run only after a human review of the diff).

The build never installs, runs, or deploys any tool named in the workbook.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CATALOG = REPO / "tools" / "catalog"
INGEST = REPO / "tools" / "scripts" / "ingest_registry.py"
SCOPE_CHECK = REPO / "tools" / "governance" / "scope_check.py"
INDEX = CATALOG / "index.json"

KINDS = [
    "master_tool",
    "rat_reference",
    "device_family",
    "workflow_phase",
    "governance_control",
    "glossary_term",
    "inventory_field",
    "research_reference",
    "start_here",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def ids_by_kind(records: list[dict]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for record in records:
        out.setdefault(str(record.get("kind")), []).append(str(record.get("id")))
    for kind in out:
        out[kind] = sorted(out[kind])
    return out


def compare_record_sets(
    name: str, built_records: list[dict], committed_records: list[dict]
) -> list[str]:
    """Compare two catalogues of the same file, reporting set and content drift."""
    problems: list[str] = []
    if ids_by_kind(built_records) != ids_by_kind(committed_records):
        problems.append(f"record set drift in {name}")
    built_map = {str(record.get("id")): record for record in built_records}
    committed_map = {str(record.get("id")): record for record in committed_records}
    for record_id in sorted(committed_map):
        if record_id not in built_map:
            continue  # already reported as set drift
        if json.dumps(built_map[record_id], sort_keys=True, default=str) != json.dumps(
            committed_map[record_id], sort_keys=True, default=str
        ):
            problems.append(f"record content drift in {name}: {record_id}")
            break
    return problems


def compare_built(built_dir: Path, built: dict, committed: dict) -> list[str]:
    problems: list[str] = []
    built_counts = built.get("counts", {})
    committed_counts = committed.get("counts", {})
    for kind in KINDS:
        if built_counts.get(kind) != committed_counts.get(kind):
            problems.append(
                f"count drift {kind}: built={built_counts.get(kind)} committed={committed_counts.get(kind)}"
            )
    built_files = built.get("files", {})
    committed_files = committed.get("files", {})
    if built.get("schema_version") != committed.get("schema_version"):
        problems.append("schema version drift: built=%r committed=%r" % (
            built.get("schema_version"), committed.get("schema_version")
        ))
    if (built.get("workbook") or {}).get("sha256") != (committed.get("workbook") or {}).get("sha256"):
        problems.append("workbook hash drift between build and committed catalogue")
    if built.get("policy") != committed.get("policy"):
        problems.append("policy drift between build and committed catalogue")
    for name, meta in sorted(committed_files.items()):
        if meta.get("kind") not in KINDS:
            continue
        if name not in built_files:
            problems.append(f"missing built file {name}")
            continue
        file = CATALOG / name
        if not file.exists():
            problems.append(f"missing committed file {name}")
            continue
        built_records = load_json(built_dir / name).get("records", [])
        committed_records = load_json(file).get("records", [])
        if meta.get("count") is not None and meta.get("count") != len(committed_records):
            problems.append(f"count drift {name}: meta={meta.get('count')} records={len(committed_records)}")
        problems.extend(compare_record_sets(name, built_records, committed_records))
    for name in sorted(built_files):
        if name not in committed_files:
            problems.append(f"extra built file {name}")
    return problems


def schema_validation_problems(report: dict, workbook_sha256: str) -> list[str]:
    """Fail closed when schema validation is unavailable or reported errors."""
    validation = report.get("schema_validation") or {}
    problems: list[str] = []
    if validation.get("enabled") is not True:
        detail = validation.get("errors") or ["schema validation was skipped"]
        if isinstance(detail, (list, tuple)):
            detail = "; ".join(str(item) for item in detail)
        problems.append(f"schema validation not enabled: {detail}")
    else:
        errors = list(validation.get("errors") or [])
        if not errors and (report.get("summary") or {}).get("errors"):
            errors = [f"{report['summary']['errors']} record(s) failed validation"]
        if errors:
            problems.append("schema validation errors: " + "; ".join(str(item) for item in errors[:10]))
    if report.get("workbook_sha256") != workbook_sha256:
        problems.append("validation report workbook hash mismatch")
    return problems


def write_catalogue(built_dir: Path, built_index: dict) -> list[str]:
    """Copy generated files into the catalogue, removing stale record files."""
    committed_index = load_json(INDEX) if INDEX.exists() else {}
    stale = sorted(set(committed_index.get("files", {})) - set(built_index.get("files", {})))
    for name in stale:
        target = CATALOG / name
        if target.exists():
            target.unlink()
    for name, source in sorted(built_index.get("files", {}).items()):
        if (built_dir / name).exists():
            shutil.copyfile(built_dir / name, CATALOG / name)
    for name in ("_schema.json", "_validation_report.json", "index.json"):
        if (built_dir / name).exists():
            shutil.copyfile(built_dir / name, CATALOG / name)
    return stale


def scope_smoke(audit_path: Path) -> list[str]:
    """Exercise the scope gate: one allow, one approval-required, one deny."""
    problems: list[str] = []
    cases = [
        (["--tool", "1", "--action", "query", "--target", "127.0.0.1", "--session", "S-DEMO-001"], 0),
        (["--tool", "2", "--action", "query", "--target", "127.0.0.1", "--session", "S-DEMO-001"], 2),
        (["--tool", "999", "--action", "query", "--target", "127.0.0.1", "--session", "S-DEMO-001"], 3),
    ]
    for extra, expected in cases:
        result = subprocess.run(
            [sys.executable, str(SCOPE_CHECK), *extra, "--audit", str(audit_path)],
            capture_output=True,
            text=True,
            cwd=REPO,
        )
        if result.returncode != expected:
            problems.append(
                f"scope check {extra[1]}/{extra[3]} expected exit {expected}, got {result.returncode}"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and verify the offline tool catalogue.")
    parser.add_argument("--workbook", required=True, help="path to the source .xlsx registry")
    parser.add_argument("--write", action="store_true", help="replace the committed catalogue with the build")
    parser.add_argument("--json", action="store_true", help="emit a JSON summary")
    parser.add_argument("--skip-tests", action="store_true", help="skip the pytest suite")
    parser.add_argument("--skip-scope", action="store_true", help="skip the scope-gate smoke checks")
    args = parser.parse_args(argv)

    workbook = Path(args.workbook).expanduser().resolve()
    if not workbook.exists():
        print(f"ERROR: workbook not found: {workbook}", file=sys.stderr)
        return 2

    built_dir = Path(tempfile.mkdtemp(prefix="catalog-build-"))
    try:
        ingest = subprocess.run(
            [sys.executable, str(INGEST), "--workbook", str(workbook), "--out", str(built_dir)],
            capture_output=True,
            text=True,
        )
        if ingest.returncode != 0:
            print("ERROR: ingest failed", file=sys.stderr)
            print(ingest.stdout[-4000:], file=sys.stderr)
            print(ingest.stderr[-4000:], file=sys.stderr)
            return 1

        built_index = load_json(built_dir / "index.json")
        built_hash = sha256(workbook)
        workbook_ok = built_index["workbook"]["sha256"] == built_hash
        if not workbook_ok:
            print(f"ERROR: workbook hash mismatch: expected {built_index['workbook']['sha256']} got {built_hash}", file=sys.stderr)
            return 1

        report_path = built_dir / "_validation_report.json"
        if not report_path.exists():
            print("ERROR: ingest did not produce _validation_report.json", file=sys.stderr)
            return 1
        validation_problems = schema_validation_problems(load_json(report_path), built_hash)
        if validation_problems:
            print("ERROR: schema validation gate failed", file=sys.stderr)
            for problem in validation_problems:
                print(f"  - {problem}", file=sys.stderr)
            return 1

        if args.write:
            stale = write_catalogue(built_dir, built_index)
            if stale:
                print(f"Removed {len(stale)} stale catalogue file(s): {', '.join(stale)}", file=sys.stderr)
            print(f"Wrote catalogue to {CATALOG} from {workbook.name}")
            return 0

        if not INDEX.exists():
            print("ERROR: committed catalogue missing; run with --write to generate it", file=sys.stderr)
            return 1

        committed_index = load_json(INDEX)
        problems = compare_built(built_dir, built_index, committed_index)
        if problems:
            print("BUILD FAILED: catalogue drift", file=sys.stderr)
            for problem in problems:
                print(f"  - {problem}", file=sys.stderr)
            return 1

        summary = {
            "status": "ok",
            "workbook_sha256": built_hash,
            "counts": built_index["counts"],
            "catalogue_committed": True,
            "schema_validation": "enabled",
            "drift": [],
        }
        if not args.json:
            print("BUILD OK")
            print(f"  workbook sha256: {built_hash}")
            print(f"  records: {sum(built_index['counts'].values())}")
            for kind in KINDS:
                print(f"    {kind}: {built_index['counts'].get(kind, 0)}")
        if args.json:
            print(json.dumps(summary, indent=2))

        runtime_problems = []
        if not args.skip_tests:
            tests = subprocess.run(
                [sys.executable, "-m", "pytest", "tests"],
                capture_output=True,
                text=True,
                cwd=REPO,
            )
            if tests.returncode != 0:
                runtime_problems.append("pytest suite failed")
                print(tests.stdout[-2000:], file=sys.stderr)
                print(tests.stderr[-2000:], file=sys.stderr)
        if not args.skip_scope:
            runtime_problems.extend(scope_smoke(built_dir / "audit.log.jsonl"))
        if runtime_problems:
            print("BUILD FAILED: runtime checks", file=sys.stderr)
            for problem in runtime_problems:
                print(f"  - {problem}", file=sys.stderr)
            return 1
        if not args.json:
            print("RUNTIME OK")
        return 0
    finally:
        shutil.rmtree(built_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())