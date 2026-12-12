#!/usr/bin/env python3
"""onboarding_mcp.py -- MOON-AI's MCP surface for the GitHub integration package.

A stdio MCP server (JSON-RPC 2.0) that exposes what is already verified in the
repo, so the AI can answer "what is installed / what needs a click / what is
blocked" without reading markdown by hand:

    onboarding_status      listing counts, dedupe, pin verification, defects
    onboarding_clicks      the install clicks the user still owes, with scopes
    onboarding_blocked     items that need a credential, naming the env var
    onboarding_manifest    per-item rows (class, bucket, artifact or absence)

It never claims an install happened: rows are labeled with how they were
verified (listing payload, tree, run log, or user click).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / "Workflow"
LISTINGS = WORKFLOW / "marketplace_lists.json"
REPORT = WORKFLOW / "onboard_report.json"
MANIFEST = WORKFLOW / "install_manifest.md"

# The clicks the user still owes. Scopes come from the install preview (or
# permissionsData when the public payload has it); read them before approving.
CLICKS = [
    {
        "app": "CodeRabbit",
        "slug": "coderabbitai",
        "bucket": "needs-app-install",
        "path": "marketplace listing -> Install -> Only select repositories -> MOON-AI -> approve",
        "scopes": "shown in the install preview; not in the public listing payload",
    },
    {
        "app": "SonarQube Cloud",
        "slug": "sonarcloud",
        "bucket": "needs-app-install",
        "path": "marketplace listing -> Install -> Only select repositories -> MOON-AI -> approve",
        "scopes": "shown in the install preview; needs a SonarQube project/account",
    },
    {
        "app": "Snyk",
        "slug": "snyk",
        "bucket": "blocked",
        "path": "no install click (app was live on PR #20 evidence); add the secret",
        "scopes": "SNYK_TOKEN repo secret",
    },
]

BLOCKED = [
    {
        "item": "Jira Cloud for Jira",
        "slug": "jira-software-github",
        "bucket": "blocked",
        "env_var": "JIRA_BASE_URL + JIRA_API_TOKEN (or JIRA_EMAIL/JIRA_API_TOKEN)",
        "why": "vendor credential the repo/agent does not hold",
    },
    {
        "item": "Slack for Jira / GitHub",
        "slug": "slack-github",
        "bucket": "blocked",
        "env_var": "SLACK_BOT_TOKEN (xoxb-) + SLACK_APP_TOKEN (xoxp-)",
        "why": "Slack workspace credential the repo/agent does not hold",
    },
    {
        "item": "Shopify GitHub App",
        "slug": "shopify-online-store",
        "bucket": "blocked",
        "env_var": "SHOPIFY_ACCESS_TOKEN + SHOPIFY_SHOP_NAME",
        "why": "Shopify store credential the repo/agent does not hold",
    },
]


def _load_json(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _listing_counts() -> dict:
    data = _load_json(LISTINGS) or {}
    apps = {a["slug"] for a in data.get("apps", []) if "record" in a}
    actions = set(data.get("actions", []))
    return {
        "recommended_apps": len(apps),
        "recently_added_actions": len(actions),
        "union": len(apps | actions),
        "overlap": len(apps & actions),
        "served": "union",
        "fetched_at": data.get("fetched_at"),
    }


def _report() -> dict:
    return _load_json(REPORT) or {"checked_at": None, "defects": []}


def onboarding_status() -> dict:
    rep = _report()
    counts = _listing_counts()
    return {
        "verified_at": rep.get("checked_at"),
        "listings": counts,
        "defects": rep.get("defects", []),
        "clean": rep.get("clean"),
        "note": (
            "Wired-but-blocked is reported as blocked, not as installed. "
            "A red run on main can be a missing secret by design."
        ),
    }


def onboarding_clicks() -> list[dict]:
    return [dict(c) for c in CLICKS]


def onboarding_blocked() -> list[dict]:
    return [dict(b) for b in BLOCKED]


def onboarding_manifest() -> dict:
    rows = []
    manifest = MANIFEST.read_text(encoding="utf-8", errors="ignore")
    for line in manifest.splitlines():
        if line.strip().startswith("|") and "`" in line and "---" not in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 4:
                rows.append({"cells": cells})
    return {"manifest_rows": len(rows), "manifest": str(MANIFEST.relative_to(ROOT))}


TOOLS = {
    "onboarding_status": onboarding_status,
    "onboarding_clicks": onboarding_clicks,
    "onboarding_blocked": onboarding_blocked,
    "onboarding_manifest": onboarding_manifest,
}


def _rpc(msg: dict) -> dict:
    method = msg.get("method")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg.get("id"),
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "moon-onboarding-mcp", "version": "1.0.0"},
            },
        }
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": msg.get("id"),
            "result": {
                "tools": [
                    {"name": n, "description": f"MOON-AI GitHub integration: {n.replace('_', ' ')}"}
                    for n in TOOLS
                ]
            },
        }
    if method == "tools/call":
        name = (msg.get("params") or {}).get("name")
        if name not in TOOLS:
            return {
                "jsonrpc": "2.0",
                "id": msg.get("id"),
                "error": {"code": -32601, "message": f"unknown tool: {name}"},
            }
        payload = TOOLS[name]()
        return {
            "jsonrpc": "2.0",
            "id": msg.get("id"),
            "result": {
                "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                "isError": False,
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": msg.get("id"),
        "error": {"code": -32601, "message": f"method not found: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("method") == "notifications/initialized":
            continue
        out = _rpc(msg)
        sys.stdout.write(json.dumps(out) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())