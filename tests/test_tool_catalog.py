"""Tests for the registry ingestion pipeline and offline catalogue loader."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

REPO = Path(__file__).resolve().parents[1]
INGEST_PATH = REPO / "tools" / "scripts" / "ingest_registry.py"
CATALOG = REPO / "tools" / "catalog"

SPEC = importlib.util.spec_from_file_location("ingest_registry", INGEST_PATH)
assert SPEC is not None and SPEC.loader is not None
ingest = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ingest)

SHEET_COLUMNS = {
    "START HERE": ["Topic", "Details"],
    "Master Tool Registry": [
        "ID", "Domain", "Device / asset type", "Capability category",
        "Tool / project", "What it is useful for", "Platform / environment",
        "Official source", "Safety / deployment note",
    ],
    "RAT & Spyware Security": [
        "Group", "Tool / reference", "What it does / why it matters",
        "Platform / scope", "Official documentation / source", "Safe-use / defensive note",
    ],
    "Device Coverage": [
        "Device / asset family", "Examples", "Security coverage to consider",
        "Example tools / resources",
    ],
    "Security Workflow": ["Phase", "Activities", "Deliverable", "Guardrail"],
    "Safety Governance": ["Control", "Minimum requirement"],
    "Glossary": ["Term", "Meaning", "Practical note"],
    "Asset Inventory Fields": [
        "Field", "Why it matters", "Example / expected value", "Required?", "Handling note",
    ],
    "Research References": [
        "Source / framework", "What it validates in this workbook", "Coverage relevance",
        "Official URL", "Notes",
    ],
}

ROWS = {
    "START HERE": [["smoke test", "temporary fixture"]],
    "Master Tool Registry": [[
        "T-TEST", "Test", "test device", "testing", "TestTool",
        "smoke test", "test", "https://example.com/testtool", "test only",
    ]],
    "RAT & Spyware Security": [[
        "TestGroup", "RAT-Test", "smoke test", "test", "https://example.com/rat", "test only",
    ]],
    "Device Coverage": [["TestDevice", "dev", "coverage", "tools"]],
    "Security Workflow": [["Phase 1", "activities", "deliverable", "guardrail"]],
    "Safety Governance": [["Control", "requirement"]],
    "Glossary": [["Term", "meaning", "note"]],
    "Asset Inventory Fields": [[
        "field", "why", "example", "Yes", "handling",
    ]],
    "Research References": [[
        "Source", "validates", "relevance", "https://example.com/source", "notes",
    ]],
}


def build_workbook(path: Path) -> None:
    wb = Workbook()
    wb.remove(wb.worksheets[0])
    for sheet, columns in SHEET_COLUMNS.items():
        ws = wb.create_sheet(sheet)
        ws.append(columns)
        for row in ROWS[sheet]:
            ws.append(row)
    wb.save(path)


class IngestTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.workbook = self.tmp / "fixture.xlsx"
        self.out = self.tmp / "catalog"
        build_workbook(self.workbook)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_ingest_builds_valid_catalogue(self) -> None:
        code = ingest.main(["--workbook", str(self.workbook), "--out", str(self.out)])
        self.assertEqual(code, 0)
        report = json.loads((self.out / "_validation_report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["summary"]["errors"], 0)

        sys.path.insert(0, str(REPO / "tools" / "catalog"))
        try:
            from loader import load_catalog
        finally:
            sys.path.remove(str(REPO / "tools" / "catalog"))

        catalog = load_catalog(self.out)
        self.assertTrue(catalog.is_valid(), catalog.errors)
        self.assertEqual(catalog.counts["master_tool"], 1)
        self.assertEqual(catalog.counts["rat_reference"], 1)
        self.assertEqual(catalog.counts["start_here"], 1)
        self.assertEqual(catalog.get("T-TEST")["deployable"], False)
        self.assertEqual(catalog.get("rat-001")["classification"], "awareness_or_defensive")

    def test_missing_required_cell_fails(self) -> None:
        build_workbook(self.workbook)
        import openpyxl

        wb = openpyxl.load_workbook(self.workbook)
        ws = wb["Master Tool Registry"]
        ws["I2"] = ""  # Safety / deployment note
        wb.save(self.workbook)

        code = ingest.main(["--workbook", str(self.workbook), "--out", str(self.out)])
        self.assertEqual(code, 1)
        report = json.loads((self.out / "_validation_report.json").read_text(encoding="utf-8"))
        self.assertGreater(report["summary"]["errors"], 0)

    def test_loader_rejects_tampered_deploy_flag(self) -> None:
        self.assertEqual(ingest.main(["--workbook", str(self.workbook), "--out", str(self.out)]), 0)
        path = self.out / "master_tool_registry.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["records"][0]["deployable"] = True
        path.write_text(json.dumps(data), encoding="utf-8")

        sys.path.insert(0, str(REPO / "tools" / "catalog"))
        try:
            from loader import load_catalog
        finally:
            sys.path.remove(str(REPO / "tools" / "catalog"))

        catalog = load_catalog(self.out)
        self.assertFalse(catalog.is_valid())
        self.assertTrue(any("deployable" in message for message in catalog.errors))


class RealCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(REPO / "tools" / "catalog"))
        try:
            from loader import load_catalog
        finally:
            sys.path.remove(str(REPO / "tools" / "catalog"))
        cls.catalog = load_catalog(CATALOG)

    def test_real_catalogue_is_valid_and_non_deployable(self) -> None:
        self.assertTrue(self.catalog.is_valid(), self.catalog.errors)
        self.assertEqual(self.catalog.counts["master_tool"], 142)
        self.assertEqual(self.catalog.counts["rat_reference"], 37)
        for kind in ("master_tool", "rat_reference"):
            for record in self.catalog.by_kind(kind):
                self.assertFalse(record["deployable"], record["id"])
                self.assertTrue(record["source"].startswith("https://"), record["id"])
        for record in self.catalog.by_kind("rat_reference"):
            self.assertEqual(record["classification"], "awareness_or_defensive")


if __name__ == "__main__":
    unittest.main()