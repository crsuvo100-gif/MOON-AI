# Reproducible build: workbook → validated catalogue

This project turns the source workbook into a normalized, validated, reference
catalogue and checks that the governance gate and tests still pass. It builds
data only: it installs, runs, or deploys nothing from the catalogue.

Source of truth: `ultimate_cybersecurity_asset_and_tool_master_registry.xlsx`
(committed next to this file; identical copy under `~/Downloads/Telegram
Desktop/`).

Catalogue (generated, committed): `tools/catalog/`
Scripts: `tools/scripts/build.py`, `tools/ingest_registry.py`, `tools/governance/scope_check.py`
Policy: `tools/governance/POLICY.md`

---

## 1. Requirements

- Python 3.10+ (3.11/3.12 tested in this workspace).
- `openpyxl` for reading the workbook.
- `pytest` for the build's runtime test gate (it is a project dependency).

The build runs the default tier (`-m "not slow and not e2e"`); opt into the
slow/e2e tiers with CI's separate commands, not the build.

```bash
cd ~/Projects/MOON-AI
python3 -c "import openpyxl, pytest, sys; print(sys.version.split()[0], openpyxl.__version__, pytest.__version__)"
```

If either is missing:

```bash
python3 -m pip install --user openpyxl pytest
```

---

## 2. One-shot build (recommended)

```bash
cd ~/Projects/MOON-AI
python3 tools/scripts/build.py \
  --workbook ultimate_cybersecurity_asset_and_tool_master_registry.xlsx
```

What it does:

1. Records the workbook SHA-256.
2. Ingests all sheets (including START HERE) into a temporary directory and validates the schema
   and cross-sheet references.
3. Compares the result with the committed catalogue: record count per kind,
   every record id, and every committed record's normalized content hash.
4. Runs the default pytest tier (`pytest tests`; the project config adds `-q` and
   deselects opt-in `slow`/`e2e`); those tiers run separately in CI.
5. Runs scope-gate smoke checks (allow, needs-approval, deny-by-unknown-tool).
6. Prints a summary and exits `0` only if the catalogue is valid, reproducible,
   and the runtime checks pass.

Expected output on the committed workbook:

```text
BUILD OK
  workbook sha256: 681539a53a7294e514e5f5ded70e6637d69a0178b1b4b4c292ae0b7b67bc533e
  records: 307
    master_tool: 142
    rat_reference: 37
    device_family: 46
    workflow_phase: 10
    governance_control: 12
    glossary_term: 14
    inventory_field: 22
    research_reference: 11
    start_here: 13
RUNTIME OK
```

`RUNTIME OK` means the tests passed (one optional UI test is skipped when
Textual's harness is not installed) and the gate smoke checks returned the
expected exit codes.

Exit codes: `0` success, `1` build/validation/runtime failure.

Useful flags:

- `--write` — after a successful build, replace `tools/catalog/` with the
  generated files and refresh `index.json` (only do this after reviewing the
  diff).
- `--json` — machine-readable summary.
- `--skip-tests`, `--skip-scope` — for fast iteration only; never use them for
  a release candidate.

---

## 3. Build without committing (read-only)

The default run never modifies the repository. If the catalogue is already
current, this is the whole verification:

```bash
python3 tools/scripts/build.py --workbook ultimate_cybersecurity_asset_and_tool_master_registry.xlsx
```

If the workbook changed, the summary reports differences (`catalogue differs`
or per-kind count changes) and exits `1`. Do not silence it with `--write`
until you have reviewed what changed.

### 3.1 Makefile wrapper (project virtualenv)

The project has a dedicated `.venv` (`make bootstrap` / `make install`). Use it
for catalogue work so the optional Textual UI test actually executes:

```bash
make catalogue       # workbook -> validate -> rebuild -> tests -> scope gate
make catalogue-write # applies workbook edits, then re-run make catalogue
```

`make catalogue` is the same build as section 2 with `.venv/bin/python`; it
exits `0` only when the regenerated catalogue matches the committed one and all
gates pass. After `catalogue-write`, the build must still report `0` problems
before you commit. The `catalogue` CI job runs this same command on every
push and pull request.

---

## 4. Committing a regenerated catalogue

Only when the workbook is the authorized source and the diff is understood:

```bash
cd ~/Projects/MOON-AI
python3 tools/scripts/build.py \
  --workbook ultimate_cybersecurity_asset_and_tool_master_registry.xlsx --write

git diff --stat tools/catalog index.json
git diff tools/catalog/index.json | head -80
git status --short tools/catalog index.json
```

`index.json` records the workbook SHA-256, generated time, per-kind counts,
record counts, and per-record content hashes. Review that the hash changed for
a reason you can explain; a hash change with an unchanged workbook means a
bug in the build, so investigate before committing.

Commit the generated files together with the workbook change, and note the
source hash in the commit message:

```text
catalog: rebuild from workbook sha256 681539a5

- ingest 307 records across all sheets
- validation: 0 errors, 0 warnings
```

---

## 5. Tests

```bash
python3 -m pytest tests
```

Expected on the default tier in this workspace: `995 passed, 1 skipped,
101 deselected` (the 101 are the opt-in `slow`/`e2e` tests). The full suite,
including opt-in tiers, is `1095 passed, 2 skipped`. The default tier's skip
is the optional headless Textual UI launch, skipped when
`textual.testing` is unavailable.

Coverage includes: schema/id/link checks, cross-sheet references, build
reproducibility against the committed catalogue, gate allow/deny cases
(unknown tool, out-of-scope target, approval-required, denied action), and
audit-chain tampering detection.

The build runs the same suite automatically, so a green build implies the tests
passed. Run them directly when working on the gate or ingest.

---

## 6. Exercise the gate (dry run)

These commands evaluate decisions only. They do not run any tool and write
decisions to a temporary audit log (or `audit/audit.log.jsonl` if you pass
`--audit`). The allowlist contains two example entries: a local, read-only
`query` on `127.0.0.1` for tool 1 (no approval) and tool 2 (approval required).
Replace the examples for real use — they are not authorization.

```bash
cd ~/Projects/MOON-AI

# allow (exit 0)
python3 tools/governance/scope_check.py \
  --tool 1 --action query --target 127.0.0.1 --session S-DEMO-001; echo $?

# approval required, none supplied (exit 2)
python3 tools/governance/scope_check.py \
  --tool 2 --action query --target 127.0.0.1 --session S-DEMO-001; echo $?

# denied action (exit 3)
python3 tools/governance/scope_check.py \
  --tool 1 --action deploy --target 127.0.0.1 --session S-DEMO-001; echo $?

# target outside the entry (exit 3)
python3 tools/governance/scope_check.py \
  --tool 1 --action query --target 10.0.0.5 --session S-DEMO-001; echo $?

# unknown tool (exit 3)
python3 tools/governance/scope_check.py \
  --tool 999 --action query --target 127.0.0.1 --session S-DEMO-001; echo $?
```

Expected results:

| Case | Exit | Decision | Reason |
| --- | ---: | --- | --- |
| tool 1 query 127.0.0.1 | 0 | allow | — |
| tool 2 query 127.0.0.1 | 2 | needs_approval | `approval_required` |
| tool 1 deploy 127.0.0.1 | 3 | deny | `action_denied:deploy`, `no_allowlist_entry` |
| tool 1 query 10.0.0.5 | 3 | deny | `target_outside_scope` |
| tool 999 query 127.0.0.1 | 3 | deny | `tool_not_in_catalogue`, `no_allowlist_entry` |

Add a negative test for every new restriction. A rule that has no failing case
is not enforced.

Verify the audit chain after gate runs:

```bash
python3 tools/audit.py verify audit/audit.log.jsonl
```

`valid: True` and exit `0`. If it fails, the log was edited, truncated, or
tampered with — treat that as a security event and stop.

Runtime logs are gitignored (`audit/*.jsonl`); the build's smoke checks write
to a temporary log and remove it. Keep any production log at
`audit/audit.log.jsonl` or another path and verify it after each run.

---

## 7. Updating the workbook

1. Replace the workbook and record its new SHA-256.
2. Run the read-only build and read the diff report.
3. Review every added/removed/changed record. Do not regenerate blindly.
4. Update any dependent documentation, approvals, and allowlist entries.
5. Run the full build with `--write`, review `git diff`, and commit the
   workbook, catalogue, index, and validation report together.
6. If the change removes a record, check that no approval still references it;
   approvals are target/tool-specific and expire.

If the workbook is not the authorized source for your environment, stop and
use your own source; do not overwrite the catalogue with it.

---

## 8. Determinism and hashes

- The build compares counts, record ids, and normalized content hashes, so
  Python/library version noise in unrelated fields does not fail a build.
- `index.json` and `_validation_report.json` include a UTC timestamp, so they
  are not byte-identical between runs; the comparison is semantic, not bytewise.
- The committed catalogue must match the committed workbook SHA-256. A
  mismatched hash means the workbook changed after the last build.
- `index.json` currently stores the workbook's absolute path. For shared
  artifacts, replace it with a repository-relative path before committing
  (the build does not depend on the path, only on the hash).

---

## 9. Troubleshooting

**`catalogue differs` / exit 1**
The workbook or ingest logic changed since the last build. Run with `--write`
only after reading the diff; otherwise fix the cause. Do not delete the
catalogue to make the check pass.

**`openpyxl` missing**
Install it (see §1). The build does not vendor a parser.

**`ModuleNotFoundError` for `app.terminal.ui`**
The optional UI test skips only when `textual.testing` is missing. When the
harness is present, an app import failure fails the test, so a broken app
import is not hidden. Install the optional UI dependencies (including
Textual's test harness) and rerun the test directly.

**Gate returns `2` for a tool you expected to allow**
The entry has `require_approval: true`, or the session is missing/expired.
Supply `--approval` with a valid, unexpired, matching approval record. It will
still not allow unknown tools or out-of-scope targets.

**Gate returns `3` with `no_allowlist_entry`**
The exact tool/action/target combination is not listed. Add an explicit entry
only with owner authorization and a review; do not add a wildcard "any target"
as a shortcut.

**`audit verify` fails**
Treat the log as compromised. Preserve it, do not truncate it, and follow the
incident section of `tools/governance/POLICY.md`.

**Build passes but the catalogue looks wrong**
Check the per-kind counts and the validation report; the build validates
structure, not business correctness. Review the source sheet and the diffs.

---

## 10. What a passing build does not mean

A green build means the catalogue is internally consistent and reproducible
from the workbook, and the gate rejects the cases it is tested for. It does not
mean the catalogue is complete, accurate about current tool behavior, legally
usable, or authorization to do anything. See `tools/governance/POLICY.md` for
the reference-only and prohibited-use rules.