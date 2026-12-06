#!/usr/bin/env python3
"""Shallow-clone the 20 Marketplace action repos into downloads/source/.

Reads marketplace.csv (written by refresh_marketplace.py).  Existing complete
clones are skipped, so the script is resumable.  Results are written to
downloads/actions.results.json after every repo, and a CSV is generated at
the end.  No app source is fetched: the recommended Apps are SaaS/OAuth
integrations, and the only public app repo links are either an org profile
or an 803 MB upstream editor repo, not standalone app source.
"""
from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "downloads" / "source"
RESULTS = ROOT / "downloads" / "actions.results.json"
OUT_CSV = ROOT / "downloads" / "actions.csv"
LOCK = threading.Lock()
PINS: dict[str, str] = {}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_pins() -> None:
    """Read the committed SHA per slug so re-runs restore the pinned revision."""
    try:
        with (ROOT / "downloads" / "actions.csv").open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                commit = (r.get("commit") or "").strip()
                if r.get("status") == "ok" and commit:
                    PINS[r["slug"]] = commit
    except FileNotFoundError:
        pass


def run(cmd: list[str], timeout: int = 1200) -> subprocess.CompletedProcess:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)


def git(dest: Path, *args: str) -> str:
    p = run(["git", "-C", str(dest), *args], timeout=120)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    return p.stdout.strip()


def valid_clone(dest: Path) -> bool:
    if not (dest / ".git").exists():
        return False
    try:
        git(dest, "rev-parse", "--is-inside-work-tree")
        return True
    except Exception:
        return False


def restore_pin(dest: Path, pin: str | None) -> tuple[str, str | None]:
    """Return (head, note) after restoring the pinned SHA when it can be fetched."""
    head = git(dest, "rev-parse", "HEAD")
    if not pin or head == pin:
        return head, None
    try:
        git(dest, "fetch", "--depth", "1", "origin", pin)
        git(dest, "checkout", "--detach", pin)
        return pin, None
    except Exception as exc:
        return head, f"pinned {pin[:12]} not fetched; kept {head[:12]}: {exc}"


def clone_one(row: dict) -> dict:
    slug = row["slug"]
    url = (row.get("repository_url") or "").strip()
    result: dict = {
        "slug": slug,
        "repository_url": url,
        "latest_release": row.get("latest_release"),
        "cloned_at": None,
        "commit": None,
        "branch": None,
        "size_bytes": None,
        "status": "unknown",
        "note": "",
    }
    dest = SRC / slug

    if not url.startswith("https://github.com/"):
        result["status"] = "skipped"
        result["note"] = "no GitHub repository URL on the Marketplace listing"
        return result

    # ci/cd org profile (circleci) is not a repo
    if url.rstrip("/").endswith("/circleci-public"):
        result["status"] = "skipped"
        result["note"] = "GitHub org profile, not an application repository"
        return result

    if valid_clone(dest):
        pin = PINS.get(slug)
        if not pin:
            result.update({
                "commit": git(dest, "rev-parse", "HEAD"),
                "branch": git(dest, "rev-parse", "--abbrev-ref", "HEAD"),
                "size_bytes": sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()),
                "status": "ok",
                "cloned_at": now(),
                "note": "existing clone kept (no pin recorded)",
            })
            return result
        try:
            head, note = restore_pin(dest, pin)
            if not note:
                result.update({
                    "commit": git(dest, "rev-parse", "HEAD"),
                    "branch": git(dest, "rev-parse", "--abbrev-ref", "HEAD"),
                    "size_bytes": sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()),
                    "status": "ok",
                    "cloned_at": now(),
                    "note": "existing clone kept (pin matches)",
                })
                return result
        except Exception as exc:
            result["note"] = f"existing clone invalid: {exc}"
            # fall through to a fresh clone when the existing checkout is unusable

    # Fresh clone
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    started = time.time()
    try:
        p = run([
            "git", "clone", "--depth", "1", "--single-branch", "--no-tags",
            "--quiet", url, str(dest),
        ], timeout=1800)
        if p.returncode != 0:
            raise RuntimeError(p.stderr.strip() or f"git clone exited {p.returncode}")
        pin = PINS.get(slug)
        head, note = restore_pin(dest, pin) if pin else (None, "")
        result.update({
            "commit": git(dest, "rev-parse", "HEAD"),
            "branch": git(dest, "rev-parse", "--abbrev-ref", "HEAD"),
            "size_bytes": sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()),
            "status": "ok",
            "cloned_at": now(),
            "note": f"clone_seconds={int(time.time() - started)}" + (f"; {note}" if note else ""),
        })
    except Exception as exc:
        result["status"] = "error"
        result["note"] = str(exc)[:500]
        shutil.rmtree(dest, ignore_errors=True)
    return result


def main() -> int:
    SRC.mkdir(parents=True, exist_ok=True)
    with (ROOT / "marketplace.csv").open(newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("list") == "recently-added"]
    if not rows:
        print("No recently-added action rows in marketplace.csv", file=sys.stderr)
        return 2

    try:
        results: dict[str, dict] = json.loads(RESULTS.read_text(encoding="utf-8"))
    except Exception:
        results = {}

    load_pins()

    def needs_clone(row: dict) -> bool:
        res = results.get(row["slug"], {})
        if res.get("status") != "ok":
            return True
        pin = PINS.get(row["slug"])
        return bool(pin and res.get("commit") != pin)

    todo = [r for r in rows if needs_clone(r)]
    print(f"actions={len(rows)} already_ok={len(rows) - len(todo)} to_clone={len(todo)}", flush=True)

    def work(row: dict) -> dict:
        return clone_one(row)

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(work, r): r for r in todo}
        for i, fut in enumerate(as_completed(futures), 1):
            row = futures[fut]
            try:
                res = fut.result()
            except Exception as exc:
                res = {"slug": row["slug"], "status": "error", "note": str(exc)[:500]}
            with LOCK:
                results[res["slug"]] = res
                RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"[{i}/{len(todo)}] {res['slug']}: {res['status']} {res.get('note','')}", flush=True)

    # Rebuild CSV in the original marketplace order.
    order = {r["slug"]: i for i, r in enumerate(rows)}
    ordered = [results[s] for s in sorted(results, key=lambda s: order.get(s, 999))]
    fields = ["slug", "repository_url", "latest_release", "status", "commit", "branch",
              "size_bytes", "cloned_at", "note"]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for res in ordered:
            w.writerow(res)

    ok = sum(1 for r in ordered if r.get("status") == "ok")
    print(f"done: {ok}/{len(ordered)} cloned; results={RESULTS}", flush=True)
    return 0 if ok == len(ordered) else 1


if __name__ == "__main__":
    raise SystemExit(main())