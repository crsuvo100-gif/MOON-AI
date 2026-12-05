#!/usr/bin/env python3
"""Ingest the cybersecurity asset/tool registry workbook into offline JSON.

The workbook is the source of truth for *what exists*; this tool only
normalises it, classifies safety state, and validates the result. It does
not install, run, or execute any tool named in the catalogue.

Outputs (under --out, default tools/catalog):
    index.json                     counts, workbook hash, policy
    _schema.json                   JSON Schema (draft 2020-12) for all record kinds
    _validation_report.json        per-sheet checks, counts, errors, warnings
    master_tool_registry.json      142 normalised tool records
    rat_spyware_security.json      37 awareness/defensive references (not deployable)
    device_coverage.json           46 asset families
    security_workflow.json         10 phases
    safety_governance.json         12 controls
    glossary.json                  14 terms
    asset_inventory_fields.json    22 fields
    research_references.json       11 sources

Exit code 0 only when every record validates.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import openpyxl
except ImportError:  # pragma: no cover
    print("openpyxl is required: pip install openpyxl", file=sys.stderr)
    raise SystemExit(2)

SCHEMA_VERSION = 1
MAX_TEXT = 2000
REPO_ROOT = Path(__file__).resolve().parents[2]


def _workbook_ref(workbook: Path) -> str:
    """Prefer a repo-relative path so index.json is portable across machines."""
    try:
        return str(workbook.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(workbook)

POLICY = {
    "statement": (
        "This catalogue is an inventory and reference. It is not a deployment "
        "instruction set. No tool may be deployed on a system without the owner's "
        "written authorization for that specific asset, method, and time window."
    ),
    "prohibited": [
        "covert or hidden deployment",
        "stealth or persistence mechanisms",
        "credential theft or brute-force credential capture",
        "unauthorized access, scanning, or assessment",
        "evasion of detection or logging",
    ],
    "deployable_master_records": False,
    "rat_records": "awareness_or_defensive only; never executable deployment guidance",
}

# sheet -> (kind, display name, required fields)
SHEETS: dict[str, dict[str, Any]] = {
    "Master Tool Registry": {
        "kind": "master_tool",
        "title": "Master Tool Registry",
        "required": [
            "ID", "Domain", "Device / asset type", "Capability category",
            "Tool / project", "What it is useful for", "Platform / environment",
            "Official source", "Safety / deployment note",
        ],
    },
    "RAT & Spyware Security": {
        "kind": "rat_reference",
        "title": "RAT & Spyware Security",
        "required": [
            "Group", "Tool / reference", "What it does / why it matters",
            "Platform / scope", "Official documentation / source",
            "Safe-use / defensive note",
        ],
    },
    "Device Coverage": {
        "kind": "device_family",
        "title": "Device Coverage",
        "required": [
            "Device / asset family", "Examples", "Security coverage to consider",
            "Example tools / resources",
        ],
    },
    "Security Workflow": {
        "kind": "workflow_phase",
        "title": "Security Workflow",
        "required": ["Phase", "Activities", "Deliverable", "Guardrail"],
    },
    "Safety Governance": {
        "kind": "governance_control",
        "title": "Safety Governance",
        "required": ["Control", "Minimum requirement"],
    },
    "Glossary": {
        "kind": "glossary_term",
        "title": "Glossary",
        "required": ["Term", "Meaning", "Practical note"],
    },
    "Asset Inventory Fields": {
        "kind": "inventory_field",
        "title": "Asset Inventory Fields",
        "required": ["Field", "Why it matters", "Example / expected value", "Required?", "Handling note"],
    },
    "Research References": {
        "kind": "research_reference",
        "title": "Research References",
        "required": ["Source / framework", "What it validates in this workbook",
                    "Coverage relevance", "Official URL", "Notes"],
    },
}

START_HERE_SHEET = "START HERE"
OUTPUT_FILES = {
    "master_tool": "master_tool_registry.json",
    "rat_reference": "rat_spyware_security.json",
    "device_family": "device_coverage.json",
    "workflow_phase": "security_workflow.json",
    "governance_control": "safety_governance.json",
    "glossary_term": "glossary.json",
    "inventory_field": "asset_inventory_fields.json",
    "research_reference": "research_references.json",
}

URL_FIELDS = ("source", "url", "official_source")


def _clean(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(int(value)) if float(value).is_integer() else str(value)
    return str(value).strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_url(value: str) -> bool:
    return value.startswith("http://") or value.startswith("https://")


def _read_sheet(ws) -> list[dict[str, str]]:
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [_clean(h) for h in rows[0]]
    records: list[dict[str, str]] = []
    for raw in rows[1:]:
        if raw is None or all(_clean(cell) == "" for cell in raw):
            continue
        record = {}
        for index, header in enumerate(headers):
            if not header:
                continue
            record[header] = _clean(raw[index] if index < len(raw) else None)
        records.append(record)
    return records


def _map_records(sheet: str, spec: dict[str, Any], rows: list[dict[str, str]]) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    mapped: list[dict[str, Any]] = []

    for line_no, row in enumerate(rows, start=2):
        missing = [field for field in spec["required"] if _clean(row.get(field)) == ""]
        if missing:
            errors.append(f"{sheet}!line {line_no}: missing required {missing}")
            continue

        if spec["kind"] == "master_tool":
            record = {
                "id": _clean(row["ID"]),
                "kind": "master_tool",
                "domain": row["Domain"],
                "asset_type": row["Device / asset type"],
                "category": row["Capability category"],
                "tool": row["Tool / project"],
                "purpose": row["What it is useful for"],
                "platform": row["Platform / environment"],
                "source": row["Official source"],
                "safety_note": row["Safety / deployment note"],
                "safety_state": "authorized-only",
                "deployable": False,
            }
            if not _is_url(record["source"]):
                errors.append(f"master_tool!{record['id']}: source is not an http(s) URL")
            if not record["id"].replace(".", "").replace("-", "").isalnum():
                errors.append(f"master_tool!{record['id']}: id is not alphanumeric/.- safe")

        elif spec["kind"] == "rat_reference":
            record = {
                "id": f"rat-{len(mapped) + 1:03d}",
                "kind": "rat_reference",
                "group": row["Group"],
                "tool": row["Tool / reference"],
                "purpose": row["What it does / why it matters"],
                "platform_scope": row["Platform / scope"],
                "source": row["Official documentation / source"],
                "safe_use_note": row["Safe-use / defensive note"],
                "classification": "awareness_or_defensive",
                "deployable": False,
            }
            if not _is_url(record["source"]):
                warnings.append(f"rat_reference!{record['id']}: source is not an http(s) URL")

        elif spec["kind"] == "device_family":
            record = {
                "id": f"device-{len(mapped) + 1:03d}",
                "kind": "device_family",
                "family": row["Device / asset family"],
                "examples": row["Examples"],
                "coverage": row["Security coverage to consider"],
                "example_tools": row["Example tools / resources"],
            }

        elif spec["kind"] == "workflow_phase":
            record = {
                "id": f"phase-{len(mapped) + 1:02d}",
                "kind": "workflow_phase",
                "phase": row["Phase"],
                "activities": row["Activities"],
                "deliverable": row["Deliverable"],
                "guardrail": row["Guardrail"],
            }

        elif spec["kind"] == "governance_control":
            record = {
                "id": f"gov-{len(mapped) + 1:02d}",
                "kind": "governance_control",
                "control": row["Control"],
                "requirement": row["Minimum requirement"],
            }

        elif spec["kind"] == "glossary_term":
            record = {
                "id": f"term-{len(mapped) + 1:02d}",
                "kind": "glossary_term",
                "term": row["Term"],
                "meaning": row["Meaning"],
                "practical_note": row["Practical note"],
            }

        elif spec["kind"] == "inventory_field":
            record = {
                "id": f"field-{len(mapped) + 1:02d}",
                "kind": "inventory_field",
                "field": row["Field"],
                "why_it_matters": row["Why it matters"],
                "example": row["Example / expected value"],
                "required": row["Required?"].lower() in {"yes", "y", "true"},
                "handling_note": row["Handling note"],
            }

        else:  # research_reference
            record = {
                "id": f"ref-{len(mapped) + 1:02d}",
                "kind": "research_reference",
                "source": row["Source / framework"],
                "validates": row["What it validates in this workbook"],
                "coverage_relevance": row["Coverage relevance"],
                "url": row["Official URL"],
                "notes": row["Notes"],
            }
            if not _is_url(record["url"]):
                errors.append(f"research_reference!{record['id']}: official URL is not http(s)")

        for key, value in record.items():
            if key in {"id", "kind"} or not isinstance(value, str):
                continue
            if len(value) > MAX_TEXT:
                warnings.append(f"{record['kind']}:{record['id']}: field '{key}' truncated to {MAX_TEXT} chars")
                record[key] = value[:MAX_TEXT]

        mapped.append(record)

    if not mapped and not errors:
        errors.append(f"{sheet}: no data rows found")
    return mapped, errors, warnings


def _schema() -> dict[str, Any]:
    text = {"type": "string", "minLength": 1, "maxLength": MAX_TEXT}
    url = {"type": "string", "pattern": "^https?://.+"}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "moon-tool-catalog/schema/1",
        "title": "MOON tool registry record",
        "oneOf": [
            {
                "type": "object",
                "required": ["id", "kind", "domain", "asset_type", "category", "tool",
                             "purpose", "platform", "source", "safety_note",
                             "safety_state", "deployable"],
                "properties": {
                    "id": {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"},
                    "kind": {"const": "master_tool"},
                    "domain": text,
                    "asset_type": text,
                    "category": text,
                    "tool": text,
                    "purpose": text,
                    "platform": text,
                    "source": url,
                    "safety_note": text,
                    "safety_state": {"enum": ["authorized-only", "defensive", "awareness"]},
                    "deployable": {"const": False},
                },
                "additionalProperties": False,
            },
            {
                "type": "object",
                "required": ["id", "kind", "group", "tool", "purpose", "platform_scope",
                             "source", "safe_use_note", "classification", "deployable"],
                "properties": {
                    "id": {"type": "string", "pattern": "^rat-[0-9]{3,}$"},
                    "kind": {"const": "rat_reference"},
                    "group": text,
                    "tool": text,
                    "purpose": text,
                    "platform_scope": text,
                    "source": url,
                    "safe_use_note": text,
                    "classification": {"const": "awareness_or_defensive"},
                    "deployable": {"const": False},
                },
                "additionalProperties": False,
            },
            {
                "type": "object",
                "required": ["id", "kind", "family", "examples", "coverage", "example_tools"],
                "properties": {
                    "id": {"type": "string", "pattern": "^device-[0-9]{3,}$"},
                    "kind": {"const": "device_family"},
                    "family": text,
                    "examples": text,
                    "coverage": text,
                    "example_tools": text,
                },
                "additionalProperties": False,
            },
            {
                "type": "object",
                "required": ["id", "kind", "phase", "activities", "deliverable", "guardrail"],
                "properties": {
                    "id": {"type": "string", "pattern": "^phase-[0-9]{2,}$"},
                    "kind": {"const": "workflow_phase"},
                    "phase": text,
                    "activities": text,
                    "deliverable": text,
                    "guardrail": text,
                },
                "additionalProperties": False,
            },
            {
                "type": "object",
                "required": ["id", "kind", "control", "requirement"],
                "properties": {
                    "id": {"type": "string", "pattern": "^gov-[0-9]{2,}$"},
                    "kind": {"const": "governance_control"},
                    "control": text,
                    "requirement": text,
                },
                "additionalProperties": False,
            },
            {
                "type": "object",
                "required": ["id", "kind", "term", "meaning", "practical_note"],
                "properties": {
                    "id": {"type": "string", "pattern": "^term-[0-9]{2,}$"},
                    "kind": {"const": "glossary_term"},
                    "term": text,
                    "meaning": text,
                    "practical_note": text,
                },
                "additionalProperties": False,
            },
            {
                "type": "object",
                "required": ["id", "kind", "field", "why_it_matters", "example", "required", "handling_note"],
                "properties": {
                    "id": {"type": "string", "pattern": "^field-[0-9]{2,}$"},
                    "kind": {"const": "inventory_field"},
                    "field": text,
                    "why_it_matters": text,
                    "example": text,
                    "required": {"type": "boolean"},
                    "handling_note": text,
                },
                "additionalProperties": False,
            },
            {
                "type": "object",
                "required": ["id", "kind", "source", "validates", "coverage_relevance", "url", "notes"],
                "properties": {
                    "id": {"type": "string", "pattern": "^ref-[0-9]{2,}$"},
                    "kind": {"const": "research_reference"},
                    "source": text,
                    "validates": text,
                    "coverage_relevance": text,
                    "url": url,
                    "notes": text,
                },
                "additionalProperties": False,
            },
        ],
        "description": (
            "Catalogue records. Every record kind is reference material; none is an "
            "executable deployment payload. Master tools are authorized-only, RAT "
            "records are awareness/defensive, and all records are non-deployable."
        ),
    }


def ingest(workbook: Path, out_dir: Path) -> int:
    if not workbook.is_file():
        print(f"workbook not found: {workbook}", file=sys.stderr)
        return 2

    wb = openpyxl.load_workbook(workbook, data_only=True, read_only=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    start_rows = _read_sheet(wb[START_HERE_SHEET]) if START_HERE_SHEET in wb.sheetnames else []
    index: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "generated_by": "tools/scripts/ingest_registry.py",
        "workbook": {
            "path": _workbook_ref(workbook),
            "sha256": _sha256(workbook),
            "sheets": wb.sheetnames,
        },
        "policy": POLICY,
        "counts": {},
        "files": {},
    }

    total_errors: list[str] = []
    total_warnings: list[str] = []
    sheet_reports: dict[str, Any] = {}

    for sheet, spec in SHEETS.items():
        if sheet not in wb.sheetnames:
            total_errors.append(f"{sheet}: sheet missing from workbook")
            sheet_reports[sheet] = {"kind": spec["kind"], "count": 0, "errors": ["sheet missing"]}
            continue
        rows = _read_sheet(wb[sheet])
        records, errors, warnings = _map_records(sheet, spec, rows)
        total_errors.extend(errors)
        total_warnings.extend(warnings)
        sheet_reports[sheet] = {
            "kind": spec["kind"],
            "count": len(records),
            "errors": errors,
            "warnings": warnings,
        }
        out = {
            "schema_version": SCHEMA_VERSION,
            "kind": spec["kind"],
            "title": spec["title"],
            "count": len(records),
            "records": records,
        }
        filename = OUTPUT_FILES[spec["kind"]]
        (out_dir / filename).write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        index["files"][filename] = {"kind": spec["kind"], "count": len(records)}
        index["counts"][spec["kind"]] = len(records)

    if start_rows:
        start_records = []
        for index_no, row in enumerate(start_rows, start=1):
            start_records.append({
                "id": f"topic-{index_no:02d}",
                "kind": "start_here",
                "topic": row.get("Topic", ""),
                "detail": row.get("Details", ""),
            })
        (out_dir / "start_here.json").write_text(
            json.dumps({"schema_version": SCHEMA_VERSION, "kind": "start_here",
                        "count": len(start_records), "records": start_records},
                       indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        index["files"]["start_here.json"] = {"kind": "start_here", "count": len(start_records)}
        index["counts"]["start_here"] = len(start_records)

    (out_dir / "_schema.json").write_text(json.dumps(_schema(), indent=2) + "\n", encoding="utf-8")

    # Schema-validate every emitted record (requires jsonschema; fail closed if absent).
    schema_validation: dict[str, Any] = {"enabled": False, "errors": []}
    try:
        import jsonschema  # noqa: F401
        from jsonschema import Draft202012Validator

        schema = json.loads((out_dir / "_schema.json").read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema)
        problems: list[str] = []
        for filename in index["files"]:
            if filename == "start_here.json":
                continue  # free-text index, not a record kind
            data = json.loads((out_dir / filename).read_text(encoding="utf-8"))
            for record in data.get("records", []):
                for error in validator.iter_errors(record):
                    path = "/".join(str(part) for part in error.path) or "<root>"
                    problems.append(f"{filename}:{record.get('id')}: {path} {error.message}")
        schema_validation = {"enabled": True, "errors": problems}
        total_errors.extend(problems)
    except ImportError:
        reason = "jsonschema is required for schema validation; install with: pip install jsonschema"
        schema_validation = {"enabled": False, "errors": [reason]}
        total_errors.append(reason)

    report = {
        "schema_version": SCHEMA_VERSION,
        "workbook_sha256": index["workbook"]["sha256"],
        "generated_at_utc": index["generated_at_utc"],
        "sheets": sheet_reports,
        "schema_validation": schema_validation,
        "summary": {
            "records_total": sum(index["counts"].values()),
            "errors": len(total_errors),
            "warnings": len(total_warnings),
        },
        "errors": total_errors,
        "warnings": total_warnings[:200],
    }
    (out_dir / "_validation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    (out_dir / "index.json").write_text(
        json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"ingested {report['summary']['records_total']} records from {len(SHEETS)} sheets")
    print(f"errors={len(total_errors)} warnings={len(total_warnings)}")
    for error in total_errors[:10]:
        print(f"  ERROR {error}", file=sys.stderr)
    return 0 if not total_errors else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", required=True, type=Path, help="path to the .xlsx registry")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "catalog")
    args = parser.parse_args(argv)
    return ingest(args.workbook, args.out)


if __name__ == "__main__":
    raise SystemExit(main())