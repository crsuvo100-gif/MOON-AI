"""Tests for the default-deny scope gate and the append-only audit log."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "governance"))

import scope_check  # noqa: E402
from scope_check import audit  # noqa: E402

ALLOWLIST = json.loads((REPO / "tools" / "config" / "allowlist.json").read_text(encoding="utf-8"))
CATALOG = REPO / "tools" / "catalog"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _approval(approval_id: str, target: str = "127.0.0.1", hours: int = 1) -> dict:
    return {
        "id": approval_id,
        "tool_id": "2",
        "action": "query",
        "target": target,
        "requested_by": "tester",
        "approved_by": "tester",
        "approved_utc": _now().isoformat(timespec="seconds"),
        "expires_utc": (_now() + timedelta(hours=hours)).isoformat(timespec="seconds"),
        "status": "approved",
    }


class ScopeCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.audit = self.tmp / "audit.log.jsonl"
        self.approvals_path = self.tmp / "approvals.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _main(self, *argv: str) -> tuple[int, dict]:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = scope_check.main(
                [
                    "--allowlist",
                    str(REPO / "tools" / "config" / "allowlist.json"),
                    "--approvals",
                    str(self.approvals_path),
                    "--audit",
                    str(self.audit),
                    "--catalog",
                    str(CATALOG),
                    *argv,
                ]
            )
        raw = buffer.getvalue()
        decision = json.loads(raw) if raw.strip() else {}
        return code, decision

    def test_allows_scoped_local_query_and_records_audit(self) -> None:
        code, last = self._main(
            "--tool", "1", "--action", "query", "--target", "127.0.0.1", "--session", "S-DEMO-001"
        )
        self.assertEqual(code, 0)
        self.assertEqual(last["decision"], "allow")
        ok, errors = audit.verify(self.audit)
        self.assertTrue(ok, errors)
        self.assertEqual(len(audit.read_entries(self.audit)), 1)

    def test_denies_unknown_tool(self) -> None:
        code, last = self._main(
            "--tool", "999", "--action", "query", "--target", "127.0.0.1", "--session", "S-DEMO-001"
        )
        self.assertEqual(code, 3)
        self.assertEqual(last["decision"], "deny")
        self.assertIn("tool_not_in_catalogue", last["reasons"])

    def test_denies_target_outside_scope(self) -> None:
        code, last = self._main(
            "--tool", "1", "--action", "query", "--target", "example.com", "--session", "S-DEMO-001"
        )
        self.assertEqual(code, 3)
        self.assertIn("target_outside_scope", last["reasons"])

    def test_denies_denied_action(self) -> None:
        code, last = self._main(
            "--tool", "1", "--action", "deploy", "--target", "127.0.0.1", "--session", "S-DEMO-001"
        )
        self.assertEqual(code, 3)
        self.assertIn("action_denied:deploy", last["reasons"])

    def test_requires_approval_when_entry_demands_it(self) -> None:
        code, last = self._main(
            "--tool", "2", "--action", "query", "--target", "127.0.0.1", "--session", "S-DEMO-001"
        )
        self.assertEqual(code, 2)
        self.assertEqual(last["decision"], "needs_approval")
        self.assertIn("approval_required", last["reasons"])

    def test_valid_approval_allows(self) -> None:
        self.approvals_path.write_text(
            json.dumps({"approvals": [_approval("APR-1")]}), encoding="utf-8"
        )
        code, last = self._main(
            "--tool",
            "2",
            "--action",
            "query",
            "--target",
            "127.0.0.1",
            "--session",
            "S-DEMO-001",
            "--approval",
            "APR-1",
        )
        self.assertEqual(code, 0)
        self.assertEqual(last["decision"], "allow")

    def test_approval_for_other_target_does_not_allow(self) -> None:
        self.approvals_path.write_text(
            json.dumps({"approvals": [_approval("APR-2", target="example.com")]}), encoding="utf-8"
        )
        code, last = self._main(
            "--tool",
            "2",
            "--action",
            "query",
            "--target",
            "127.0.0.1",
            "--session",
            "S-DEMO-001",
            "--approval",
            "APR-2",
        )
        self.assertEqual(code, 2)
        self.assertTrue(
            any(reason.startswith("approval_invalid:target_scope") for reason in last["reasons"])
        )

    def test_expired_approval_does_not_allow(self) -> None:
        self.approvals_path.write_text(
            json.dumps({"approvals": [_approval("APR-3", hours=-1)]}), encoding="utf-8"
        )
        code, last = self._main(
            "--tool",
            "2",
            "--action",
            "query",
            "--target",
            "127.0.0.1",
            "--session",
            "S-DEMO-001",
            "--approval",
            "APR-3",
        )
        self.assertEqual(code, 2)
        self.assertTrue(any("expired" in reason for reason in last["reasons"]))

    def test_rate_limit_denies(self) -> None:
        for index in range(6):
            audit.append(
                {"decision": "test", "tool_id": "1", "action": "query", "seq_note": index},
                self.audit,
            )
        code, last = self._main(
            "--tool", "1", "--action", "query", "--target", "127.0.0.1", "--session", "S-DEMO-001"
        )
        self.assertEqual(code, 3)
        self.assertIn("rate_limit_exceeded:6/6", last["reasons"])

    def test_tampered_audit_log_fails_verification(self) -> None:
        audit.append({"decision": "allow", "tool_id": "1", "action": "query"}, self.audit)
        audit.append({"decision": "allow", "tool_id": "1", "action": "query"}, self.audit)
        lines = self.audit.read_text(encoding="utf-8").splitlines()
        record = json.loads(lines[0])
        record["target"] = "10.0.0.5"
        lines[0] = json.dumps(record)
        self.audit.write_text("\n".join(lines) + "\n", encoding="utf-8")
        ok, errors = audit.verify(self.audit)
        self.assertFalse(ok)
        self.assertTrue(any("hash mismatch" in error for error in errors))

    def test_runtime_config_supplies_paths_and_json_is_compact(self) -> None:
        runtime = self.tmp / "runtime.json"
        runtime.write_text(
            json.dumps(
                {
                    "allowlist": str(REPO / "tools" / "config" / "allowlist.json"),
                    "approvals": str(self.approvals_path),
                    "audit_log": str(self.audit),
                    "catalog_root": str(CATALOG),
                }
            ),
            encoding="utf-8",
        )
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = scope_check.main(
                [
                    "--runtime",
                    str(runtime),
                    "--json",
                    "--tool",
                    "1",
                    "--action",
                    "query",
                    "--target",
                    "127.0.0.1",
                    "--session",
                    "S-DEMO-001",
                ]
            )
        raw = buffer.getvalue()
        self.assertEqual(code, 0)
        self.assertEqual(raw.count("\n"), 1, "--json must print a single compact line")
        self.assertEqual(json.loads(raw)["decision"], "allow")
        self.assertEqual(len(audit.read_entries(self.audit)), 1)

    def test_cli_paths_override_runtime(self) -> None:
        runtime = self.tmp / "runtime.json"
        runtime_audit = self.tmp / "runtime-audit.jsonl"
        runtime.write_text(json.dumps({"audit_log": str(runtime_audit)}), encoding="utf-8")
        self.approvals_path.write_text(json.dumps({"approvals": []}), encoding="utf-8")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = scope_check.main(
                [
                    "--runtime",
                    str(runtime),
                    "--json",
                    "--allowlist",
                    str(REPO / "tools" / "config" / "allowlist.json"),
                    "--approvals",
                    str(self.approvals_path),
                    "--audit",
                    str(self.audit),
                    "--catalog",
                    str(CATALOG),
                    "--tool",
                    "1",
                    "--action",
                    "query",
                    "--target",
                    "127.0.0.1",
                    "--session",
                    "S-DEMO-001",
                ]
            )
        self.assertEqual(code, 0)
        self.assertTrue(self.audit.exists(), "explicit --audit should win over the runtime log")
        self.assertFalse(
            runtime_audit.exists(), "runtime audit path should not be written when overridden"
        )


if __name__ == "__main__":
    unittest.main()
