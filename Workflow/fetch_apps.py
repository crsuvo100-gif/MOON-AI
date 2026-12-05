#!/usr/bin/env python3
"""Archive the GitHub Marketplace app listings that are recommended / recently added.

Writes one JSON per app to ./apps/<slug>.json and a combined ./apps.csv.

Usage:
    python Workflow/fetch_apps.py [--source recommended|recent|both] [--out DIR]

Reads public Marketplace pages only (no installs, no auth). Everything stored is
listing metadata plus the payload GitHub itself serves for each listing.
"""
import argparse
import csv
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "apps"
UA = "Mozilla/5.0 (compatible; moon-ai-marketplace-archive/1.0)"

# Snapshot of the two listing views captured on the day this ran. Slugs are stable
# identifiers; re-run to refresh metadata against the live pages.
RECOMMENDED = [
    "render", "lovablebot", "opencode-copilot", "gitguardian", "google-cloud-build",
    "circleci", "jira-software-github", "slack-github", "coderabbitai",
    "azure-pipelines", "travis-ci", "sonarcloud", "linear", "linear-code",
    "aws-connector-for-github", "codemagic-ci-cd", "snyk", "shopify-online-store",
    "azure-boards", "azure-pipelines-oauth",
]
RECENTLY_ADDED = [
    "jira-software-github", "slack-github", "azure-boards", "imgbot", "utterances",
    "codescene", "codefactor", "octobox", "todo", "deepscan", "depfu",
    "html-css-to-image", "datree", "pull-request-size", "boss-bounty", "ranger",
    "launchdarkly-agent", "vuegg",
]

FIELDS = ["slug", "name", "type", "owner_login", "categories", "tagline",
          "installation_count", "verified_owner", "listing_url", "docs_url",
          "pricing_url", "sources"]


def fetch(slug: str) -> str:
    url = f"https://github.com/marketplace/{slug}"
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                              "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def parse(html: str, slug: str) -> dict:
    m = re.search(
        r'<script type="application/json" data-target="react-app\.embeddedData">(.*?)</script>',
        html, re.S)
    if not m:
        raise RuntimeError("no embedded listing payload")
    payload = json.loads(m.group(1))
    listing = payload.get("payload", {}).get("listing", {})

    cats = [c.get("name") for c in listing.get("categories", []) if c.get("name")]
    return {
        "slug": listing.get("slug") or slug,
        "name": listing.get("name") or slug,
        "type": listing.get("listableType") or "",
        "owner_login": listing.get("ownerLogin") or "",
        "categories": ";".join(cats),
        "tagline": re.sub(r"\s+", " ", listing.get("shortDescription") or "").strip(),
        "installation_count": listing.get("installationCount"),
        "verified_owner": bool(listing.get("isVerifiedOwner")),
        "listing_url": f"https://github.com/marketplace/{listing.get('slug') or slug}",
        "docs_url": listing.get("documentationUrl") or "",
        "pricing_url": listing.get("pricingUrl") or "",
        "repository_url": listing.get("repositoryUrl") or "",
        "description": re.sub(r"\s+", " ", listing.get("fullDescription") or "").strip()[:4000],
        "sources": "",
        "raw": listing,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["recommended", "recent", "both"], default="both")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    wanted = []
    if args.source in ("recommended", "both"):
        wanted += [(s, "recommended") for s in RECOMMENDED]
    if args.source in ("recent", "both"):
        wanted += [(s, "recently-added") for s in RECENTLY_ADDED]

    rows = []
    # Seed from anything already archived so a partial run still writes a full CSV.
    for old in sorted(out.glob("*.json")):
        try:
            d = json.loads(old.read_text())
        except Exception:
            continue
        rows.append({k: d.get(k, "") for k in FIELDS if k != "sources"}
                    | {"sources": d.get("sources", "")})

    for slug, source in wanted:
        try:
            data = parse(fetch(slug), slug)
        except Exception as exc:
            print(f"! {slug}: {exc}", file=sys.stderr)
            continue
        data["sources"] = source
        prev_pj = out / f"{slug}.json"
        if prev_pj.exists():
            try:
                prev = json.loads(prev_pj.read_text()).get("sources", "")
            except Exception:
                prev = ""
            data["sources"] = "|".join(dict.fromkeys(
                [x for x in (prev + "|" + source).split("|") if x]))
        (out / f"{slug}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
        rows.append({k: data.get(k, "") for k in FIELDS if k != "sources"}
                    | {"sources": data["sources"]})
        print(f"+ {data['slug']:<28} {data['name'][:40]:<42} {data['categories']}")
        time.sleep(0.4)

    merged: dict[str, dict] = {}
    for r in rows:
        s = r["slug"]
        if s not in merged:
            merged[s] = r
            continue
        merged[s]["sources"] = "|".join(
            dict.fromkeys((merged[s]["sources"] + "|" + r["sources"]).split("|")))

    csv_path = HERE / "apps.csv"
    with csv_path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS + ["sources"], extrasaction="ignore")
        w.writeheader()
        for r in sorted(merged.values(), key=lambda x: (x["sources"], x["name"].lower())):
            w.writerow(r)

    print(f"\n{len(merged)} apps archived to {out} -> {csv_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
