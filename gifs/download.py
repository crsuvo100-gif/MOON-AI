#!/usr/bin/env python3
"""Download Tenor GIFs into ./gifs and record them in manifest.csv.

Usage:
    python gifs/download.py [QUERY ...] [-n LIMIT] [--max-bytes N] [--dry-run]

Reads TENOR_API_KEY from the environment. Writes only inside this folder.
"""
import argparse
import csv
import hashlib
import io
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://tenor.googleapis.com/v2/search"
HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.csv"
FIELDS = ["file", "query", "title", "created_by", "tenor_url",
          "license", "downloaded_at", "bytes", "sha256"]


def slug(text: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return text[:40] or "gif"


def fetch(query: str, limit: int, max_bytes: int):
    params = {"q": query, "limit": limit, "key": os.environ["TENOR_API_KEY"],
              "contentfilter": "medium", "media_filter": "gif"}
    url = f"{API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json_loads(resp.read())
    return data.get("results", [])


def json_loads(raw: bytes):
    import json
    return json.loads(raw.decode("utf-8", "replace"))


def safe_get(url: str, max_bytes: int):
    req = urllib.request.Request(url, headers={"User-Agent": "moon-ai-gif-stock/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        length = resp.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            return None
        data = resp.read(max_bytes + 1)
    if len(data) > max_bytes:
        return None
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("queries", nargs="*")
    ap.add_argument("-n", "--limit", type=int, default=5)
    ap.add_argument("--max-bytes", type=int, default=20 * 1024 * 1024)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not os.environ.get("TENOR_API_KEY"):
        print("TENOR_API_KEY is not set. Get a free key and export it, or add it "
              "to ~/.hermes/.env. Nothing was downloaded.", file=sys.stderr)
        return 2

    queries = args.queries
    if not queries:
        qs = (HERE / "queries.txt").read_text()
        queries = [ln.strip() for ln in qs.splitlines()
                   if ln.strip() and not ln.strip().startswith("#")]
    if not queries:
        print("No queries given and queries.txt is empty.", file=sys.stderr)
        return 2

    rows = []
    if MANIFEST.exists():
        with MANIFEST.open(newline="") as fh:
            rows = list(csv.DictReader(fh))
    known = {(r["file"], r["query"]) for r in rows}

    for q in queries:
        try:
            results = fetch(q, args.limit, args.max_bytes)
        except Exception as exc:  # keep going on per-query failures
            print(f"! {q!r}: {exc}", file=sys.stderr)
            continue
        for i, item in enumerate(results, 1):
            fmt = item.get("media_formats", {}).get("gif") or {}
            url = fmt.get("url")
            if not url:
                continue
            name = f"{slug(q)}-{i}.gif"
            if (name, q) in known:
                print(f"= skip {name} ({q})")
                continue
            if args.dry_run:
                print(f"~ {name} <- {url}")
                continue
            try:
                blob = safe_get(url, args.max_bytes)
            except Exception as exc:
                print(f"! {name}: download failed: {exc}", file=sys.stderr)
                continue
            if blob is None:
                print(f"! {name}: over --max-bytes or empty", file=sys.stderr)
                continue
            (HERE / name).write_bytes(blob)
            rows.append({
                "file": name,
                "query": q,
                "title": item.get("title", ""),
                "created_by": item.get("created_by", {}).get("name", ""),
                "tenor_url": item.get("url", ""),
                "license": "see clip",
                "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "bytes": len(blob),
                "sha256": hashlib.sha256(blob).hexdigest(),
            })
            known.add((name, q))
            print(f"+ {name}  {len(blob):,} B  <- {q}")
        time.sleep(0.25)

    if not args.dry_run:
        with MANIFEST.open("w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        print(f"\n{len(rows)} entries in {MANIFEST.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
