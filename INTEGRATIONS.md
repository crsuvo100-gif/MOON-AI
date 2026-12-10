# Integrations — adopted state for MOON-AI

What this repo needs: dependency + container CVE scanning with a real gate,
static analysis, and dependency bumps. Stack is Python (`requirements*.txt`)
plus Docker; CI runs in GitHub Actions.

## Native — GitHub already covers these, nothing to buy or install

| Concern | In place |
|---|---|
| Static analysis (SAST, Python) | GitHub default code-scanning setup (Python, Actions/JS/TS) — scheduled weekly and on pushes; green. No custom workflow: while default setup is enabled, advanced-config SARIF uploads are rejected by code scanning |
| Dependency version bumps | `.github/dependabot.yml` — pip (minor/patch grouped, major separate) + github-actions, weekly |
| Secret scanning / push protection | Enabled (public repo, free) |
| CI runner | GitHub Actions (`ci.yml`, `pyrefly-check.yml`) |

No second SAST vendor: Snyk Code would duplicate CodeQL on the same signal and
would conflict as a required check. The one thing CodeQL cannot do is container
image scanning, which is why Snyk stays.

## Config-only — files that exist, activate once the app/credential does

| File | Why it's here |
|---|---|
| `.github/workflows/snyk.yml` | `snyk test` on `requirements.txt` + `requirements-optional.txt` and `snyk container test` against the Dockerfile, `--severity-threshold=high` gating the build; SARIF uploaded to Code Scanning; `snyk monitor` on `main`. With the secret absent, push/PR/dispatch runs **skip with a warning and a job summary** (a red X on outside contributors' PRs is noise); the **weekly schedule fails** instead, so an unscanned main can't read as healthy and the alarm isn't hidden by the skip. Live on `main`. |
| `.github/dependabot.yml` | Already valid at the path Dependabot reads; no app needed to run. |

`.snyk` is deliberately absent: there are no ignores/regards to justify one
yet. Add it when the first real "won't fix" appears.

## Needs your account — not done, and not claimed done

1. **`SNYK_TOKEN` secret** (Settings → Secrets and variables → Actions, or
   `gh secret set SNYK_TOKEN`). Without it the scan skips with a warning and a
   job summary on push/PR/dispatch, and the weekly run goes red — a missing
   config, not a clean bill of health.
2. **Snyk GitHub App** — optional. Adds PR comments and automatic fix PRs on top
   of the check the workflow already provides. Install: listing → Install →
   this repo. The install preview is the only place that shows the scopes the
   app will ask for; it is empty in the public listing payload, so I'm not
   stating them.

## State, measured rather than assumed

Runs so far: PR #6 (`47451814393`, `pull_request`) skipped with
`SNYK_TOKEN is not set`, and the run on `main` (`47531978040`) failed with the
same cause. Neither is a clean bill of health, and nothing was scanning at all.
After the skip/redesign below, an unconfigured `main` push is green with a
warning and a "scanning is NOT configured" job summary, and the weekly schedule
goes red until the secret is added — visible without painting every push red.

## Blocked on a credential

Nothing. Every remaining item is either a secret you own or a click you make.

## Verified on the listing (not inferred)

Snyk's Marketplace entry: Free plan, **$0**, not per-repo/per-seat, open to
individuals and small orgs; "unlimited tests on open-source projects, 200
tests/month on private projects". `MOON-AI` is public, so the 200/month cap does
not apply. `snyk@1.1309.1` is both the pinned version and the current release.

## Not part of this setup

`Workflow/` (untracked, 35 archived listings) is a catalogue, not an adopted
setup: Imgbot, utterances, todo and boss-bounty do nothing for a Python/Docker
repo, and two of the listed apps duplicate native coverage. Nothing there is
installed and nothing there is needed.