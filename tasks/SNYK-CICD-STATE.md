# Snyk CI — executed record + handoff

Recorded: 2026-12-05 (UTC) · task_id `2a241b12b001` · ledger: `tasks/ledger.json` · repo `main` @ `1928ac1`

## Status

> **Superseded 2026-12-12:** the Snyk workflow was retired and replaced by
> `.github/workflows/dependency-scan.yml` — `pip-audit` for the Python requirements
> files and Trivy for the container image. No token, no app install, no SARIF upload.
> This record stays as history; the replacement's measured state is in
> `Workflow/install_manifest.md` (current-state block) and the workflow file itself.

The Snyk workflow is **live on `main` and green on push**, but **no Snyk scan has ever executed**.
The only reason was a missing credential: `SNYK_TOKEN` is not configured as a repo secret or org secret.
The workflow was therefore honest about *not* scanning rather than pretending to.

## What was executed

1. Audited secrets/CLI: `gh secret list` → 0 repo secrets, 0 org secrets; no local Snyk CLI/token. Red was caused by the absent credential, not by workflow logic or Snyk.
2. Reworked the token gate in `.github/workflows/snyk.yml`:
   - new `Check for SNYK_TOKEN` step → `has_token` output, job summary, `::warning` annotation
   - `schedule` → `::error` + `exit 1` (unscanned `main` must not read as healthy)
   - push / `pull_request` / `workflow_dispatch` → warning + summary + exit 0
   - header comment documents the trigger matrix; threshold stays `high`
3. Updated `INTEGRATIONS.md` (it still claimed the workflow was PR-only on a branch and that a skip "looked green" — both wrong).
4. Committed `6337af1` (`ci(snyk): skip loudly when unconfigured, fail weekly until secret added`) and `1928ac1` (`ci: verify push-triggered Snyk skip runs green`, empty verification commit).

Behavior matrix after the change:

| Event | Result | Why |
|---|---|---|
| `push` (main) | success | secret absent → skip loudly |
| `pull_request` | success | outside contributors' PRs don't show a red X from a missing secret |
| `workflow_dispatch` | success | manual verification |
| `schedule` (weekly) | **failure** | unscanned `main` must be unmissable |

Skip line emitted: `Snyk skipped: no SNYK_TOKEN (warning + job summary written).`

## Verified evidence

- Run `47534078259` — event `push`, sha `1928ac1`, conclusion **success**, log contains the skip line and the job summary.
- Run `47533872024` — `workflow_dispatch`, sha `6337af1`, conclusion **success**, job `Scan (dependencies + image)` success.
- Run `47533867224` — push on `6337af1`, **cancelled** by the workflow's own `concurrency` group when a manual run superseded it. Not a defect.
- Local harness on the extracted bash: `schedule` → exit 1; `pull_request` and `workflow_dispatch` → exit 0 with summary written. (The schedule branch's `exit 1` was proven by simulating the event; no real cron was triggered.)
- Pre-change history: run `47532205092` (push, `f4bbc78`) failed on the missing token; run `47451814393` (PR #6) skipped. Both superseded by the new behavior.
- Working tree clean at `1928ac1`; secrets still **0** (nothing was set, none claimed).

## Why push is not fail-closed any more — and the revert path

The old gate was red on every push/PR while the token was missing: that trains people to re-run past red and hides a real missing credential. The trade is that push/PR no longer block on scanning. The weekly schedule remains a hard gate, so `main` cannot be silently unscanned for long.

If you want fail-closed on push instead, revert `6337af1` (or change the `exit 1` condition to cover `push` too) — one file, one line, no rebuild. Owner decision was to keep push green because that was the instruction at the time.

## Open item (the only one)

```
cd /home/meow/Projects/MOON-AI && gh secret set SNYK_TOKEN
```

Public repo → Snyk free tier is sufficient; a GitHub App is only needed for PR annotations, not for the CLI check. After that the next `push` to `main` runs `snyk test` on `requirements.txt` + `requirements-optional.txt` and `snyk container test` on `Dockerfile` at `--severity-threshold=high`, uploads SARIF to Code Scanning, and calls `snyk monitor` on main. A high-severity finding will then gate the build by design — that is intended, not a regression.

## Notes (benign, already known)

- Both pushes reported the repo's **signed-commit rule was bypassed** (`Bypassed rule violations ... Commits must have verified signatures`). Not changed by this work.
- actions/checkout/setup-node on Node.js 20 are being forced to Node.js 24 (deprecation warning). Not blocking.
- `.gitmodules` has a submodule path with no URL → checkout warning only; job still succeeds.

## Ready for the next task

State right now: clean tree, `main` at `1928ac1`, all other CI green (secret scanning, push protection, Dependabot, CodeQL with 30 alerts / 0 open), no servers or background processes running, no uncommitted work.

Brief template for the next ask:

1. What is the goal (one sentence) and what counts as done?
2. Which repo/branch/commit base (`main` @ `1928ac1` unless stated)?
3. Is a credential/config change needed, or is it code/docs only? (I will not invent secrets or placeholders.)
4. Commit/push expected? (Convention here: save and push to `main`.)
5. Any checks that must stay red/unbroken while work happens? (e.g. the weekly Snyk schedule is red until the token exists.)
