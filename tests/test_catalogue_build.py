"""Tests for the catalogue build's reproducibility and drift detection."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
BUILD_PATH = REPO / "tools" / "scripts" / "build.py"
WORKBOOK = REPO / "ultimate_cybersecurity_asset_and_tool_master_registry.xlsx"
CATALOG = REPO / "tools" / "catalog"


def _load_build_module():
    spec = importlib.util.spec_from_file_location("moon_catalogue_build", BUILD_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD = _load_build_module()


def _record(record_id: str, **fields) -> dict:
    return {"id": record_id, "kind": "master_tool", **fields}


class CompareRecordSetsTests(unittest.TestCase):
    def test_identical_sets_are_clean(self) -> None:
        records = [_record("A", title="One"), _record("B", title="Two")]
        self.assertEqual(BUILD.compare_record_sets("master_tool_registry.json", records, records), [])

    def test_added_record_is_set_drift(self) -> None:
        committed = [_record("A")]
        built = [_record("A"), _record("B")]
        problems = BUILD.compare_record_sets("master_tool_registry.json", built, committed)
        self.assertEqual(len(problems), 1)
        self.assertIn("record set drift", problems[0])

    def test_removed_record_is_set_drift(self) -> None:
        committed = [_record("A"), _record("B")]
        built = [_record("A")]
        problems = BUILD.compare_record_sets("master_tool_registry.json", built, committed)
        self.assertEqual(len(problems), 1)
        self.assertIn("record set drift", problems[0])

    def test_changed_content_is_content_drift(self) -> None:
        problems = BUILD.compare_record_sets(
            "master_tool_registry.json",
            [_record("A", title="Edited")],
            [_record("A", title="Original")],
        )
        self.assertEqual(problems, ["record content drift in master_tool_registry.json: A"])

    def test_kind_change_is_set_and_content_drift(self) -> None:
        problems = BUILD.compare_record_sets(
            "master_tool_registry.json",
            [_record("A", kind="glossary_term")],
            [_record("A", kind="master_tool")],
        )
        self.assertEqual(len(problems), 2)
        self.assertIn("record set drift", problems[0])
        self.assertIn("record content drift", problems[1])


class CompareBuiltTests(unittest.TestCase):
    def test_count_drift_is_reported(self) -> None:
        problems = BUILD.compare_built(
            Path("."),
            {"counts": {"master_tool": 1}},
            {"counts": {"master_tool": 2}, "files": {}},
        )
        self.assertEqual(problems, ["count drift master_tool: built=1 committed=2"])

    def test_missing_committed_file_is_reported(self) -> None:
        problems = BUILD.compare_built(
            Path("."),
            {"counts": {}},
            {"counts": {}, "files": {"ghost.json": {"kind": "master_tool"}}},
        )
        self.assertEqual(problems, ["missing committed file ghost.json"])

    def test_content_drift_is_reported_from_committed_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            catalog = Path(tmp)
            (catalog / "master_tool_registry.json").write_text(
                json.dumps({"records": [_record("A", title="Original")]}), encoding="utf-8"
            )
            built_dir = Path(tmp) / "built"
            built_dir.mkdir()
            (built_dir / "master_tool_registry.json").write_text(
                json.dumps({"records": [_record("A", title="Edited")]}), encoding="utf-8"
            )
            built = {"counts": {"master_tool": 1}, "files": {}}
            committed = {
                "counts": {"master_tool": 1},
                "files": {"master_tool_registry.json": {"kind": "master_tool"}},
            }
            with mock.patch.object(BUILD, "CATALOG", catalog):
                problems = BUILD.compare_built(built_dir, built, committed)
        self.assertEqual(problems, ["record content drift in master_tool_registry.json: A"])


class BuildCliTests(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(WORKBOOK), "workbook not checked out")
    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "openpyxl not installed")
    def test_cli_reproduces_committed_catalogue(self) -> None:
        committed = json.loads((CATALOG / "index.json").read_text(encoding="utf-8"))
        result = subprocess.run(
            [
                sys.executable,
                str(BUILD_PATH),
                "--workbook",
                str(WORKBOOK),
                "--json",
                "--skip-tests",
                "--skip-scope",
            ],
            capture_output=True,
            text=True,
            cwd=REPO,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["catalogue_committed"], True)
        self.assertEqual(summary["workbook_sha256"], committed["workbook"]["sha256"])
        self.assertEqual(summary["counts"], committed["counts"])


if __name__ == "__main__":
    unittest.main()