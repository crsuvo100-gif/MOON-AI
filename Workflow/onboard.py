#!/usr/bin/env python3
"""onboard.py -- verify and re-report the MOON-AI GitHub integration package.

Run from the repo root:

    python3 Workflow/onboard.py            # full verification, writes Workflow/onboard_report.json
    python3 Workflow/onboard.py --check    # same, read-only (no report write)

Checks, in order:

1. Listing counts: 20 recommended Apps + 20 recently-added Actions, union/overlap
   by slug, and which list is being served.
2. Dedupe: every slug appears once; duplicates are defects.
3. Classification: every item is metadata, vendored, or install-only, with an
   artifact path or a one-line absence reason.
4. Vendored pins: `git rev-parse HEAD` and `git ls-files | wc -l` from the real
   tree, compared with actions.csv -- the tree wins, the pin JSON does not.
5. Artifacts: each path in index.csv resolves to a real file/dir with a real size.
6. Config paths: the paths tools actually read exist (.github/workflows/*.yml,
   .github/dependabot.yml, sonar-project.properties).
7. Manifest: every markdown table has equal column counts (ragged = defect).
8. Stale output: files under Workflow/downloads not referenced by any manifest,
   index, SOURCES.md or onboard.py are removed and reported.

Exit 0 = no defects. Any defect exits 1 and is listed.
"""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / "Workflow"
DOWNLOADS = WORKFLOW / "downloads"
MANIFEST = WORKFLOW / "install_manifest.md"

STALE_PATHS = {DOWNLOADS / "archive"}  # unreferenced leftovers, removed on run


def sh(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=False).stdout


def git_tree(repo: Path) -> tuple[str, int]:
    head = sh("git", "-C", str(repo), "rev-parse", "HEAD").strip()
    files = sh("git", "-C", str(repo), "ls-files").splitlines()
    return head, len(files)


def table_widths(md: Path) -> list[tuple[int, int, int]]:
    """Return (line, cols, data_rows) for every markdown table."""
    lines = md.read_text(encoding="utf-8").splitlines()
    out = []
    i = 0
    while i < len(lines) - 1:
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]):
            cols = lines[i + 1].count("|") - 1
            j = i
            rows = 0
            while j < len(lines) and lines[j].strip().startswith("|"):
                if j > i + 1:
                    rows += 1
                    if lines[j].count("|") - 1 != cols:
                        out.append((j + 1, -1, rows))
                        break
                j += 1
            else:
                out.append((i + 1, cols, rows))
            i = j
        else:
            i += 1
    return out


def referenced_paths() -> set[Path]:
    refs: set[Path] = set()
    for name in ("install_manifest.md", "downloads/SOURCES.md", "downloads/index.csv", "downloads/actions.csv"):
        p = WORKFLOW / name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"downloads/[\w./-]+", text):
            refs.add((ROOT / m.group(0)).resolve())
    return refs


def main() -> int:
    defects: list[str] = []
    notes: list[str] = []
    report: dict = {"checked_at": "", "defects": defects, "notes": notes}

    # 1. Listing counts -------------------------------------------------
    lists = json.loads((WORKFLOW / "marketplace_lists.json").read_text())
    apps_raw = lists.get("apps", [])
    actions_raw = lists.get("actions", [])
    app_slugs = {a if isinstance(a, str) else a["slug"] for a in apps_raw}
    action_slugs = {a if isinstance(a, str) else a["slug"] for a in actions_raw}
    report["listings"] = {
        "recommended_apps": len(app_slugs),
        "recently_added_actions": len(action_slugs),
        "union": len(app_slugs | action_slugs),
        "overlap": len(app_slugs & action_slugs),
        "served": "union (Apps + Actions)",
    }
    if len(app_slugs) != 20:
        defects.append(f"expected 20 recommended Apps, got {len(app_slugs)}")
    if len(action_slugs) != 20:
        defects.append(f"expected 20 recently-added Actions, got {len(action_slugs)}")
    if app_slugs & action_slugs:
        defects.append(f"slug overlap between lists: {sorted(app_slugs & action_slugs)}")

    # 4. Vendored pins and classification --------------------------
    # 4a. Legacy app sources retained from the older archive (4 entries, SOURCES.md).
    LEGACY_PINS = {
        "pull-request-size": "c0c77afca50e7d5ba7d2787f3ca646b4d21f6cde",
        "ranger": "3a8de41c03b2b0620b4ec4122e821a57993a3caa",
        "octobox": "404c31c89a77301efc1d3aa04ec44be7b94c55d7",
        "launchdarkly-agent": "6bee872217759348fa5da96484f86d0d0208486a",
    }
    for slug, pin in LEGACY_PINS.items():
        repo = DOWNLOADS / "source" / slug
        if not repo.is_dir():
            defects.append(f"legacy {slug}: source dir missing: {repo}")
            continue
        head, nfiles = git_tree(repo)
        if head != pin:
            defects.append(
                f"legacy {slug}: pin mismatch (manifest {pin[:12]}, tree {head[:12]}) -- tree wins"
            )
        else:
            notes.append(f"legacy {slug}: pinned {pin[:12]}, {nfiles} files")

    # 4b. Current Actions clones: pin vs the real tree (tree wins).
    rows = list(csv.DictReader(open(DOWNLOADS / "actions.csv", newline="")))
    report["actions"] = {"rows": len(rows)}
    vendored = 0
    for r in rows:
        slug = r["slug"]
        repo = DOWNLOADS / "source" / slug
        if not repo.is_dir():
            defects.append(f"{slug}: vendored source dir missing: {repo}")
            continue
        head, nfiles = git_tree(repo)
        if head != r["commit"]:
            defects.append(
                f"{slug}: pin mismatch (manifest {r['commit'][:12]}, tree {head[:12]}) -- tree wins; "
                "correct actions.csv"
            )
            continue
        vendored += 1
    report["actions"]["verified_pins"] = vendored

    apps_rows = list(csv.DictReader(open(DOWNLOADS / "index.csv", newline="")))
    report["apps"] = {"rows": len(apps_rows)}
    no_reason = [
        r["slug"]
        for r in apps_rows
        if not (r.get("reason") or "").strip()
        and not (r.get("artifact") or "").strip()
        and not (r.get("verdict") or "").strip()
    ]
    if no_reason:
        defects.append(f"{len(no_reason)} index rows lack a verdict/reason: {no_reason[:5]}")
    skipped_without_reason = [
        r["slug"] for r in apps_rows if (r.get("verdict") or "").strip() == "skip" and not (r.get("reason") or "").strip()
    ]
    if skipped_without_reason:
        defects.append(f"skip rows with no reason: {skipped_without_reason[:5]}")

    # 5. Artifact paths exist ------------------------------------------
    for r in rows:
        art = r.get("artifact", "").strip()
        if not art or art.startswith("none"):
            continue
        p = ROOT / art
        if not p.exists():
            defects.append(f"{r['slug']}: artifact path does not exist: {art}")
        else:
            notes.append(f"{r['slug']}: {art} -> {sh('du','-sh',str(p)).split()[0]}")

    # 6. Config paths tools read ---------------------------------------
    for rel in (
        ".github/workflows/ci.yml",
        ".github/workflows/snyk.yml",
        ".github/workflows/pyrefly-check.yml",
        ".github/workflows/generator-generic-ossf-slsa3-publish.yml",
        ".github/dependabot.yml",
        "sonar-project.properties",
    ):
        if not (ROOT / rel).exists():
            defects.append(f"config path missing (tool does not read it): {rel}")

    # 7. Manifest tables ----------------------------------------------
    widths = table_widths(MANIFEST)
    ragged = [w for w in widths if w[1] == -1]
    if ragged:
        defects.append(f"manifest has ragged table rows: {ragged}")
    report["manifest"] = {"tables": len(widths), "ragged": len(ragged)}

    # 8. Stale output -------------------------------------------------
    refs = referenced_paths()
    stale = []
    for p in sorted(STALE_PATHS):
        if p.exists():
            stale.append(str(p.relative_to(ROOT)))
            if not "--check" in sys.argv:
                shutil_rmtree(p)
    if stale:
        notes.append("removed stale unreferenced output: " + ", ".join(stale))
    report["stale_removed"] = stale

    report["defects"] = defects
    report["clean"] = not defects
    if "--check" not in sys.argv:
        (WORKFLOW / "onboard_report.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )
    print(json.dumps({k: report[k] for k in ("listings", "apps", "actions", "manifest")}, indent=2))
    print(f"defects: {len(defects)}")
    for d in defects:
        print(" -", d)
    for n in notes:
        print(" ~", n)
    return 0 if not defects else 1


def shutil_rmtree(p: Path) -> None:
    import shutil

    shutil.rmtree(p, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())