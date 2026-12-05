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


def _index(**overrides) -> dict:
    index = {
        "schema_version": 1,
        "workbook": {"sha256": "abc"},
        "policy": {"mode": "off"},
        "counts": {},
        "files": {},
    }
    index.update(overrides)
    return index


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
        built = _index(counts={"master_tool": 1})
        committed = _index(counts={"master_tool": 2})
        problems = BUILD.compare_built(Path("."), built, committed)
        self.assertEqual(problems, ["count drift master_tool: built=1 committed=2"])

    def test_schema_and_workbook_drift_are_reported(self) -> None:
        built = _index()
        committed = _index(schema_version=2, workbook={"sha256": "def"})
        problems = BUILD.compare_built(Path("."), built, committed)
        self.assertEqual(
            problems,
            [
                "schema version drift: built=1 committed=2",
                "workbook hash drift between build and committed catalogue",
            ],
        )

    def test_missing_built_file_is_reported(self) -> None:
        built = _index(files={})
        committed = _index(files={"ghost.json": {"kind": "master_tool", "count": 0}})
        problems = BUILD.compare_built(Path("."), built, committed)
        self.assertEqual(problems, ["missing built file ghost.json"])

    def test_missing_committed_file_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            catalog = Path(tmp)
            built_dir = catalog / "built"
            built_dir.mkdir()
            (built_dir / "ghost.json").write_text(
                json.dumps({"records": []}), encoding="utf-8"
            )
            built = _index(files={"ghost.json": {"kind": "master_tool", "count": 0}})
            committed = _index(files={"ghost.json": {"kind": "master_tool", "count": 0}})
            with mock.patch.object(BUILD, "CATALOG", catalog):
                problems = BUILD.compare_built(built_dir, built, committed)
        self.assertEqual(problems, ["missing committed file ghost.json"])

    def test_extra_built_file_is_reported(self) -> None:
        built = _index(files={"ghost.json": {"kind": "master_tool", "count": 0}})
        committed = _index()
        problems = BUILD.compare_built(Path("."), built, committed)
        self.assertEqual(problems, ["extra built file ghost.json"])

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
            built = _index(
                counts={"master_tool": 1},
                files={"master_tool_registry.json": {"kind": "master_tool", "count": 1}},
            )
            committed = _index(
                counts={"master_tool": 1},
                files={"master_tool_registry.json": {"kind": "master_tool", "count": 1}},
            )
            with mock.patch.object(BUILD, "CATALOG", catalog):
                problems = BUILD.compare_built(built_dir, built, committed)
        self.assertEqual(problems, ["record content drift in master_tool_registry.json: A"])

    def test_metadata_count_must_match_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            catalog = Path(tmp)
            (catalog / "master_tool_registry.json").write_text(
                json.dumps({"records": [_record("A")]}), encoding="utf-8"
            )
            built_dir = Path(tmp) / "built"
            built_dir.mkdir()
            (built_dir / "master_tool_registry.json").write_text(
                json.dumps({"records": [_record("A")]}), encoding="utf-8"
            )
            built = _index(
                counts={"master_tool": 1},
                files={"master_tool_registry.json": {"kind": "master_tool", "count": 1}},
            )
            committed = _index(
                counts={"master_tool": 1},
                files={"master_tool_registry.json": {"kind": "master_tool", "count": 2}},
            )
            with mock.patch.object(BUILD, "CATALOG", catalog):
                problems = BUILD.compare_built(built_dir, built, committed)
        self.assertIn("count drift master_tool_registry.json: meta=2 records=1", problems)


class SchemaValidationGateTests(unittest.TestCase):
    def test_disabled_validation_blocks_build(self) -> None:
        report = {
            "workbook_sha256": "abc",
            "schema_validation": {"enabled": False, "errors": ["jsonschema not installed"]},
            "summary": {"errors": 0},
        }
        problems = BUILD.schema_validation_problems(report, "abc")
        self.assertEqual(len(problems), 1)
        self.assertIn("not enabled", problems[0])
        self.assertIn("jsonschema not installed", problems[0])

    def test_validation_errors_block_build(self) -> None:
        report = {
            "workbook_sha256": "abc",
            "schema_validation": {"enabled": True, "errors": ["x: bad"]},
            "summary": {"errors": 1},
        }
        problems = BUILD.schema_validation_problems(report, "abc")
        self.assertEqual(len(problems), 1)
        self.assertIn("schema validation errors", problems[0])

    def test_report_hash_mismatch_blocks_build(self) -> None:
        report = {
            "workbook_sha256": "def",
            "schema_validation": {"enabled": True, "errors": []},
            "summary": {"errors": 0},
        }
        problems = BUILD.schema_validation_problems(report, "abc")
        self.assertEqual(problems, ["validation report workbook hash mismatch"])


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
        self.assertEqual(summary["schema_validation"], "enabled")
        self.assertEqual(summary["workbook_sha256"], committed["workbook"]["sha256"])
        self.assertEqual(summary["counts"], committed["counts"])

    @unittest.skipUnless(os.path.exists(WORKBOOK), "workbook not checked out")
    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "openpyxl not installed")
    def test_cli_fails_closed_without_jsonschema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp)
            (blocker / "jsonschema").mkdir()
            (blocker / "jsonschema" / "__init__.py").write_text(
                "raise ImportError('jsonschema blocked by test')\n", encoding="utf-8"
            )
            env = os.environ.copy()
            env["PYTHONPATH"] = str(blocker) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
            result = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_PATH),
                    "--workbook",
                    str(WORKBOOK),
                    "--skip-tests",
                    "--skip-scope",
                ],
                capture_output=True,
                text=True,
                cwd=REPO,
                env=env,
            )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("ERROR", result.stderr)
        self.assertTrue(
            "jsonschema" in result.stderr.lower()
            or "schema validation gate failed" in result.stderr
        )


class WriteCatalogueTests(unittest.TestCase):
    def test_write_removes_stale_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            catalog = Path(tmp)
            built_dir = catalog / "built"
            built_dir.mkdir()
            (built_dir / "new.json").write_text("{}", encoding="utf-8")
            (catalog / "old.json").write_text("{}", encoding="utf-8")
            (catalog / "_schema.json").write_text("{}", encoding="utf-8")
            built_index = _index(files={"new.json": {"kind": "master_tool", "count": 0}})
            committed_index = _index(
                files={
                    "new.json": {"kind": "master_tool", "count": 0},
                    "old.json": {"kind": "master_tool", "count": 0},
                }
            )
            with mock.patch.object(BUILD, "CATALOG", catalog), mock.patch.object(BUILD, "INDEX", catalog / "index.json"):
                (catalog / "index.json").write_text(json.dumps(committed_index), encoding="utf-8")
                stale = BUILD.write_catalogue(built_dir, built_index)
            self.assertEqual(stale, ["old.json"])
            self.assertFalse((catalog / "old.json").exists())
            self.assertTrue((catalog / "new.json").exists())


if __name__ == "__main__":
    unittest.main()