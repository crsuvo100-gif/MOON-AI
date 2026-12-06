"""Default-deny scope gate for catalogue tools.

The gate decides whether a proposed tool/action/target combination is allowed
to proceed. It never performs the action: it records the decision in the
append-only audit log and exits 0 (allow), 2 (needs approval) or 3 (deny).

A decision of "allow" means the request matches an explicitly scoped entry in
tools/config/allowlist.json and the catalogue record is reference material
(deployable: false). It is not an instruction to run anything.
"""

from __future__ import annotations

import argparse
import importlib.util
import ipaddress
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
CATALOG_DIR = REPO / "tools" / "catalog"
TOOLS_DIR = REPO / "tools"
for path in (str(REPO), str(CATALOG_DIR), str(TOOLS_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from loader import load_catalog  # noqa: E402  (paths set up above)


def _load_audit_module() -> Any:
    """Load ``tools/audit.py`` by path.

    The bare module name is ambiguous: the repo ships an ``audit/`` runtime
    directory and, when ``app`` is on ``sys.path``, ``app/tools`` wins as the
    top-level ``tools`` package. Loading by file keeps the audit log module
    unambiguous.
    """
    path = TOOLS_DIR / "audit.py"
    spec = importlib.util.spec_from_file_location("_moon_ai_audit", path)
    if spec is None or spec.loader is None:  # pragma: no cover - path is static
        raise ImportError(f"cannot load audit log module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


audit = _load_audit_module()

DEFAULT_RUNTIME = REPO / "tools" / "config" / "runtime.json"


def _parse_utc(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _target_matches(target: str, allowed: str) -> bool:
    if target == allowed:
        return True
    if allowed.startswith("*.") and (target == allowed[2:] or target.endswith(allowed[1:])):
        return True
    try:
        return ipaddress.ip_address(target) in ipaddress.ip_network(allowed, strict=False)
    except ValueError:
        return False


def _find_approval(approvals: dict[str, Any], approval_id: str) -> dict[str, Any] | None:
    for record in approvals.get("approvals", []):
        if record.get("id") == approval_id:
            return record
    return None


def _recent_action_count(
    path: Path, tool_id: str, action: str, now: datetime
) -> tuple[int, list[str]]:
    ok, errors = audit.verify(path)
    if not ok:
        return 0, errors
    cutoff = now - timedelta(minutes=1)
    count = 0
    for record in reversed(audit.read_entries(path)):
        ts = _parse_utc(record.get("ts_utc"))
        if ts is None:
            continue
        if ts < cutoff:
            break
        if record.get("tool_id") == tool_id and record.get("action") == action:
            count += 1
    return count, []


def decide(
    tool_id: str,
    action: str,
    target: str,
    *,
    allowlist: dict[str, Any],
    approvals: dict[str, Any],
    catalog_root: str | Path,
    audit_path: str | Path,
    session_id: str | None = None,
    approval_id: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = now or _now()
    denies: list[str] = []
    approvals_needed: list[str] = []

    denied_actions = allowlist.get("denied_actions") or []
    denied_tools = allowlist.get("denied_tools") or []
    if action in denied_actions:
        denies.append(f"action_denied:{action}")
    if str(tool_id) in denied_tools:
        denies.append(f"tool_denied:{tool_id}")

    record = load_catalog(catalog_root).get(str(tool_id)) if catalog_root else None
    if record is None:
        denies.append("tool_not_in_catalogue")
    else:
        if record.get("kind") not in ("master_tool", "rat_reference"):
            denies.append("catalogue_record_not_a_tool")
        if record.get("deployable") is not False:
            denies.append("catalogue_record_is_deployable")

    sessions = allowlist.get("sessions") or []
    session: dict[str, Any] | None = None
    if sessions:
        if not session_id:
            approvals_needed.append("session_required")
        else:
            session = next((s for s in sessions if s.get("id") == session_id), None)
            if session is None:
                denies.append("session_unknown")
            else:
                start = _parse_utc(session.get("valid_from_utc"))
                end = _parse_utc(session.get("valid_until_utc"))
                if (start and now < start) or (end and now > end):
                    denies.append("session_expired")

    entry = None
    for candidate in allowlist.get("actions") or []:
        if str(candidate.get("tool_id")) == str(tool_id) and candidate.get("action") == action:
            entry = candidate
            break

    if entry is None:
        denies.append("no_allowlist_entry")
    else:
        targets = entry.get("targets") or []
        if not any(_target_matches(target, str(allowed)) for allowed in targets):
            denies.append("target_outside_scope")

        require_approval = entry.get("require_approval")
        if require_approval is None:
            require_approval = (allowlist.get("defaults") or {}).get("require_approval", True)
        if session is not None and session.get("require_approval") is True:
            require_approval = True

        if require_approval:
            if not approval_id:
                approvals_needed.append("approval_required")
            else:
                approval = _find_approval(approvals, approval_id)
                problems: list[str] = []
                if approval is None:
                    problems.append("not_found")
                else:
                    if approval.get("status") != "approved":
                        problems.append("status")
                    if str(approval.get("tool_id")) != str(tool_id):
                        problems.append("tool_scope")
                    if approval.get("action") != action:
                        problems.append("action_scope")
                    if approval.get("target") != target:
                        problems.append("target_scope")
                    if not approval.get("approved_by"):
                        problems.append("no_approver")
                    expires = _parse_utc(approval.get("expires_utc"))
                    if expires is None or now >= expires:
                        problems.append("expired")
                if problems:
                    approvals_needed.append("approval_invalid:" + ",".join(problems))

    limit = None
    if entry is not None:
        limit = entry.get("rate_limit_per_minute")
    if limit is None:
        limit = (allowlist.get("defaults") or {}).get("rate_limit_per_minute")
    if limit:
        count, errors = _recent_action_count(Path(audit_path), str(tool_id), action, now)
        if errors:
            denies.append("audit_unavailable:" + "; ".join(errors))
        elif count >= int(limit):
            denies.append(f"rate_limit_exceeded:{count}/{int(limit)}")

    if denies:
        decision = "deny"
    elif approvals_needed:
        decision = "needs_approval"
    else:
        decision = "allow"

    return {
        "decision": decision,
        "reasons": denies + approvals_needed,
        "tool_id": str(tool_id),
        "action": action,
        "target": target,
        "session_id": session_id,
        "approval_id": approval_id if decision != "needs_approval" else None,
        "matched_entry": entry,
        "catalogue_id": record.get("id") if record else None,
        "checked_utc": now.isoformat(timespec="seconds"),
    }


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate a proposed tool action against the allowlist."
    )
    parser.add_argument("--tool", required=True, help="catalogue tool id, e.g. 1")
    parser.add_argument("--action", required=True, help="allowlisted action, e.g. query")
    parser.add_argument("--target", required=True, help="target host, CIDR or wildcard domain")
    parser.add_argument("--session", help="session id from the allowlist")
    parser.add_argument("--approval", help="approved request id from tools/config/approvals.json")
    parser.add_argument(
        "--allowlist",
        default=None,
        help="allowlist JSON (default: runtime config, then tools/config/allowlist.json)",
    )
    parser.add_argument(
        "--approvals",
        default=None,
        help="approvals JSON (default: runtime config, then tools/config/approvals.json)",
    )
    parser.add_argument(
        "--audit",
        default=None,
        help="audit log JSONL (default: runtime config, then audit/audit.log.jsonl)",
    )
    parser.add_argument(
        "--catalog",
        default=None,
        help="catalog directory (default: runtime config, then tools/catalog)",
    )
    parser.add_argument(
        "--runtime", default=str(DEFAULT_RUNTIME), help="runtime JSON supplying the default paths"
    )
    parser.add_argument("--json", action="store_true", help="print a compact JSON decision")
    args = parser.parse_args(argv)

    runtime = _load_json(Path(args.runtime), {})

    def _resolve(cli_value: str | None, runtime_key: str, fallback: Path) -> str:
        if cli_value:
            return cli_value
        configured = runtime.get(runtime_key)
        if configured:
            candidate = Path(str(configured))
            return str(candidate if candidate.is_absolute() else REPO / candidate)
        return str(fallback)

    allowlist_path = _resolve(
        args.allowlist, "allowlist", REPO / "tools" / "config" / "allowlist.json"
    )
    approvals_path = _resolve(
        args.approvals, "approvals", REPO / "tools" / "config" / "approvals.json"
    )
    audit_path = _resolve(args.audit, "audit_log", REPO / "audit" / "audit.log.jsonl")
    catalog_root = _resolve(args.catalog, "catalog_root", CATALOG_DIR)

    allowlist = _load_json(Path(allowlist_path), {})
    approvals = _load_json(Path(approvals_path), {"approvals": []})
    if not allowlist:
        print(
            json.dumps(
                {
                    "decision": "deny",
                    "reasons": ["allowlist_unavailable"],
                    "tool_id": args.tool,
                    "action": args.action,
                    "target": args.target,
                },
                indent=2,
            )
        )
        return 3

    decision = decide(
        args.tool,
        args.action,
        args.target,
        allowlist=allowlist,
        approvals=approvals,
        catalog_root=catalog_root,
        audit_path=audit_path,
        session_id=args.session,
        approval_id=args.approval,
    )

    try:
        stored = audit.append(
            {
                "actor": os.environ.get("USER", "unknown"),
                "policy": allowlist.get("policy_ref"),
                **{
                    key: decision[key]
                    for key in (
                        "decision",
                        "reasons",
                        "tool_id",
                        "action",
                        "target",
                        "session_id",
                        "approval_id",
                        "catalogue_id",
                        "checked_utc",
                    )
                },
            },
            audit_path,
        )
        decision["audit_hash"] = stored["hash"]
        decision["audit_seq"] = stored["seq"]
    except Exception as exc:  # fail closed: no audit trail, no allow
        decision = {
            "decision": "deny",
            "reasons": [f"audit_unavailable:{exc}"],
            "tool_id": args.tool,
            "action": args.action,
            "target": args.target,
            "session_id": args.session,
            "approval_id": args.approval,
            "catalogue_id": None,
            "checked_utc": _now().isoformat(timespec="seconds"),
            "matched_entry": None,
        }

    print(json.dumps(decision, indent=None if args.json else 2, ensure_ascii=False))
    code = {"allow": 0, "needs_approval": 2, "deny": 3}.get(str(decision["decision"]), 3)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
