#!/usr/bin/env python3
"""Refresh the MOON-AI GitHub Marketplace archive from the two live tabs.

Sources:
  * https://github.com/marketplace?type=apps&tab=recommended
  * https://github.com/marketplace?type=actions&tab=recently-added

The two listing pages are paginated/dynamic, so the script first captures the
links from the current HTML, then fetches each listing page and writes one JSON
per app/action plus marketplace.csv.  No installs, no OAuth, no third-party
permissions are performed.

Usage:
  python3 Workflow/refresh_marketplace.py            # 40 current listings
  python3 Workflow/refresh_marketplace.py --check     # list only, no writes
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APPS_DIR = ROOT / "apps"
ACTIONS_DIR = ROOT / "actions"
OUT_CSV = ROOT / "marketplace.csv"
LISTS_JSON = ROOT / "marketplace_lists.json"

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
APP_LIST = "https://github.com/marketplace?type=apps&tab=recommended"
ACTION_LIST = "https://github.com/marketplace?type=actions&tab=recently-added"

# Snapshot of the two tabs as seen by the refresher.  The --check mode re-reads
# the live pages so new listings are not silently missed.
EXPECTED_APPS = [
    "render", "lovablebot", "opencode-copilot", "gitguardian", "google-cloud-build",
    "circleci", "jira-software-github", "slack-github", "coderabbitai",
    "azure-pipelines", "travis-ci", "sonarcloud", "linear", "linear-code",
    "aws-connector-for-github", "codemagic-ci-cd", "snyk", "shopify-online-store",
    "azure-boards", "azure-pipelines-oauth",
]
EXPECTED_ACTIONS = [
    "trufflehog-oss", "metrics-embed", "the-pr-agent",
    "yq-portable-yaml-processor", "prowler-security-scan",
    "openai-codex-security", "super-linter", "rebuild-armbian-and-kernel",
    "claude-code-action-official", "checkout", "gosec-security-checker",
    "opencommit-improve-commits-with-ai", "github-readme-streak-stats-action",
    "jscpd-copy-paste-detector", "avoid-ai-writing-gate", "ssh-remote-commands",
    "generate-snake-game-from-github-contribution-grid", "gh-release", "cache",
    "rebuild-armbian",
]


def fetch(url: str, timeout: int = 60) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def embedded(html: str) -> dict:
    m = re.search(
        r'<script type="application/json" data-target="react-app\.embeddedData">(.*?)</script>',
        html, re.S,
    )
    if not m:
        raise RuntimeError("react-app.embeddedData payload not found")
    return json.loads(m.group(1))["payload"]


def links(html: str, page_type: str) -> list[str]:
    """Return marketplace listing links, deduplicated, in page order.

    App cards use /marketplace/<slug> (not /marketplace/apps/<slug>);
    action cards use /marketplace/actions/<slug>.
    """
    if page_type == "apps":
        pattern = r'href="(/marketplace/(?!new/|actions/)([A-Za-z0-9._-]+))"'
    else:
        pattern = r'href="(/marketplace/actions/([A-Za-z0-9._-]+))"'
    seen: set[str] = set()
    out: list[str] = []
    for m in re.finditer(pattern, html):
        href = m.group(1)
        if page_type == "apps" and href.startswith("/marketplace/new"):
            continue
        if href in seen:
            continue
        seen.add(href)
        out.append(href)
    return out


def app_record(slug: str, payload: dict) -> dict:
    p = payload.get("listing") or payload
    repo = p.get("repository") or {}
    return {
        "list": "recommended",
        "slug": slug,
        "name": p.get("name"),
        "listable_type": p.get("listableType"),
        "owner": p.get("ownerLogin") or p.get("owner"),
        "description": (p.get("description") or "").strip(),
        "categories": [c.get("name") for c in (p.get("categories") or []) if c.get("name")],
        "installation_count": p.get("installationCount"),
        "is_verified_owner": p.get("isVerifiedOwner"),
        "repository_url": p.get("repositoryUrl"),
        "repository_visibility": p.get("repositoryVisibility"),
        "repository_is_third_party": p.get("isThirdParty"),
        "repository_id": repo.get("id"),
        "repository_name": repo.get("name"),
        "repository_owner": repo.get("owner") if isinstance(repo.get("owner"), str) else None,
        "page_url": f"https://github.com/marketplace/{slug}",
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "https://github.com/marketplace?type=apps&tab=recommended",
    }


def action_record(slug: str, payload: dict) -> dict:
    a = payload.get("action") or {}
    repo = payload.get("repository") or {}
    rd = payload.get("releaseData") or {}
    latest = rd.get("latestRelease") or {}
    return {
        "list": "recently-added",
        "slug": slug,
        "name": a.get("name"),
        "listable_type": a.get("type"),
        "owner": a.get("ownerLogin"),
        "description": (a.get("description") or "").strip(),
        "categories": [c.get("name") for c in (a.get("categories") or []) if c.get("name")],
        "stars": a.get("stars"),
        "is_verified_owner": a.get("isVerifiedOwner"),
        "repository_url": repo.get("html_url") or f"https://github.com/{repo.get('owner')}/{repo.get('name')}",
        "repository_visibility": None,
        "repository_is_third_party": repo.get("isThirdParty"),
        "repository_id": repo.get("id"),
        "repository_name": repo.get("name"),
        "repository_owner": repo.get("owner"),
        "contributors_count": repo.get("contributorsCount"),
        "open_issues_count": repo.get("openIssuesCount"),
        "open_pull_requests_count": repo.get("openPullRequestsCount"),
        "latest_release": latest.get("tagName"),
        "latest_release_name": latest.get("name"),
        "latest_release_prerelease": latest.get("isPrerelease"),
        "page_url": f"https://github.com/marketplace/actions/{slug}",
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "https://github.com/marketplace?type=actions&tab=recently-added",
    }


def record_for(kind: str, slug: str, payload: dict) -> dict:
    if kind == "apps":
        return app_record(slug, payload)
    return action_record(slug, payload)


def main() -> int:
    check_only = "--check" in sys.argv[1:]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    print("Reading live marketplace list pages...", flush=True)
    app_html = fetch(APP_LIST)
    action_html = fetch(ACTION_LIST)
    app_links = links(app_html, "apps")
    action_links = links(action_html, "actions")
    lists = {
        "fetched_at": now,
        "apps_url": APP_LIST,
        "actions_url": ACTION_LIST,
        "apps_count": len(app_links),
        "actions_count": len(action_links),
        "apps": [h.rsplit("/", 1)[-1] for h in app_links],
        "actions": [h.rsplit("/", 1)[-1] for h in action_links],
    }
    print(f"  apps: {len(app_links)}  actions: {len(action_links)}", flush=True)
    if not check_only:
        LISTS_JSON.write_text(json.dumps(lists, indent=2) + "\n", encoding="utf-8")

    expected_apps = [s for s in EXPECTED_APPS if s in lists["apps"]]
    expected_actions = [s for s in EXPECTED_ACTIONS if s in lists["actions"]]
    missing_apps = [s for s in EXPECTED_APPS if s not in lists["apps"]]
    missing_actions = [s for s in EXPECTED_ACTIONS if s not in lists["actions"]]
    extra_apps = [s for s in lists["apps"] if s not in EXPECTED_APPS]
    extra_actions = [s for s in lists["actions"] if s not in EXPECTED_ACTIONS]
    if missing_apps or missing_actions or extra_apps or extra_actions:
        print("  NOTE: live list differs from this snapshot.")
        print(f"    missing apps: {missing_apps or 'none'}")
        print(f"    missing actions: {missing_actions or 'none'}")
        print(f"    extra apps: {extra_apps or 'none'}")
        print(f"    extra actions: {extra_actions or 'none'}")
    else:
        print("  live links match the 20 + 20 snapshot.")

    if check_only:
        print("  --check: no writes.")
        return 0

    APPS_DIR.mkdir(exist_ok=True)
    ACTIONS_DIR.mkdir(exist_ok=True)
    rows: list[dict] = []
    for kind, slugs, directory, page_type in (
        ("apps", expected_apps, APPS_DIR, "apps"),
        ("actions", expected_actions, ACTIONS_DIR, "actions"),
    ):
        for i, slug in enumerate(slugs, 1):
            # App listing URLs are /marketplace/<slug>; action URLs are
            # /marketplace/actions/<slug>.  They are different paths.
            page_url = f"https://github.com/marketplace/{slug}" if kind == "apps" else f"https://github.com/marketplace/actions/{slug}"
            print(f"[{kind}] {i:02d}/{len(slugs)} {slug}", flush=True)
            for attempt in range(3):
                try:
                    payload = embedded(fetch(page_url))
                    record = record_for(kind, slug, payload)
                    directory.joinpath(f"{slug}.json").write_text(
                        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
                    )
                    rows.append(record)
                    break
                except Exception as exc:
                    if attempt == 2:
                        print(f"  !! {slug}: {exc}", file=sys.stderr)
                    else:
                        time.sleep(2)
            time.sleep(0.35)

    if rows:
        fields = list(rows[0])
        for row in rows[1:]:
            for key in row:
                if key not in fields:
                    fields.append(key)
        with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for row in rows:
                w.writerow(row)
        print(f"Wrote {OUT_CSV} ({len(rows)} rows) and {len(rows)} JSON files.", flush=True)
    else:
        print("No rows fetched; marketplace.csv left untouched.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())