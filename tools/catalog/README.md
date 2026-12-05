# Offline tool catalogue

Generated, schema-validated JSON built from
`ultimate_cybersecurity_asset_and_tool_master_registry.xlsx`.

The workbook is the source of truth for *what exists*. This folder is the
machine-readable copy: 307 records across 9 kinds, no network access required
to use it.

| Kind | File | Count |
| --- | --- | --- |
| master_tool | `master_tool_registry.json` | 142 |
| rat_reference | `rat_spyware_security.json` | 37 |
| device_family | `device_coverage.json` | 46 |
| workflow_phase | `security_workflow.json` | 10 |
| governance_control | `safety_governance.json` | 12 |
| glossary_term | `glossary.json` | 14 |
| inventory_field | `asset_inventory_fields.json` | 22 |
| research_reference | `research_references.json` | 11 |
| start_here | `start_here.json` | 13 |

## Safety contract

Every record is reference material. There is no executable payload in this
catalogue.

- Master tools are `safety_state: authorized-only`, `deployable: false`.
  Using one requires written authorization for the specific asset, method and
  time window.
- RAT / spyware entries are `classification: awareness_or_defensive` and are
  never presented as deployment guidance. They describe threat behaviour so
  defenders can detect, scope and respond.
- Catalogue policy (also in `index.json -> policy`) prohibits covert or hidden
  deployment, stealth/persistence, credential theft or brute-force capture,
  unauthorized access, and evasion of detection or logging.

## Regenerate

```bash
python3 tools/scripts/ingest_registry.py \
  --workbook "/path/to/ultimate_cybersecurity_asset_and_tool_master_registry.xlsx" \
  --out tools/catalog
```

Exit code is `0` only when every record passes required-field and JSON Schema
validation. The report lands in `_validation_report.json`; the workbook SHA-256
is pinned in `index.json`.

## Load and query

```bash
python3 tools/catalog/loader.py tools/catalog
```

```python
import sys
sys.path.insert(0, "tools/catalog")
from loader import load_catalog

catalog = load_catalog("tools/catalog")
assert catalog.is_valid()
catalog.counts                 # {'master_tool': 142, ...}
catalog.by_kind("master_tool")
catalog.get("T-001")
catalog.search("wazuh")
```

Queries are read-only. There is no code execution path in the loader.

## Schema

`_schema.json` is a JSON Schema (draft 2020-12) with a `oneOf` per record kind,
including id patterns, URL constraints, enums and
`additionalProperties: false`. Ingestion validates every emitted record with it
when `jsonschema` is installed.

## Tests

```bash
python3 -m unittest tests.test_tool_catalog -v
```

Covers a generated fixture workbook end to end, rejection of a missing required
cell, rejection of a tampered `deployable` flag, and integrity of the checked-in
catalogue.