# Integrations — adopted state for MOON-AI

What this repo needs: dependency + container CVE scanning with a real gate,
static analysis, and dependency bumps. Stack is Python (`requirements*.txt`)
plus Docker; CI runs in GitHub Actions.

## Native — GitHub already covers these, nothing to buy or install

| Concern | In place |
|---|---|
| Static analysis (SAST, Python) | `.github/workflows/codeql.yml` — `Analyze (python)` runs on `main` |
| Dependency version bumps | `.github/dependabot.yml` — pip (minor/patch grouped, major separate) + github-actions, weekly |
| Secret scanning / push protection | Enabled (public repo, free) |
| CI runner | GitHub Actions (`ci.yml`, `pyrefly-check.yml`) |

No second SAST vendor: Snyk Code would duplicate CodeQL on the same signal and
would conflict as a required check. The one thing CodeQL cannot do is container
image scanning, which is why Snyk stays.

## Config-only — files that exist, activate once the app/credential does

| File | Why it's here |
|---|---|
| `.github/workflows/snyk.yml` | `snyk test` on `requirements.txt` + `requirements-optional.txt` and `snyk container test` against the Dockerfile, `--severity-threshold=high` gating the build; SARIF uploaded to Code Scanning; `snyk monitor` on `main`. PRs skip cleanly when the secret is absent (a red X on outside contributors' PRs is noise); a push to `main` instead **fails**, so an unscanned main can't read as healthy. Guard logic tested for both branches locally. **Lives only in open PR #6, not on `main` yet.** |
| `.github/dependabot.yml` | Already valid at the path Dependabot reads; no app needed to run. |

`.snyk` is deliberately absent: there are no ignores/regards to justify one
yet. Add it when the first real "won't fix" appears.

## Needs your account — not done, and not claimed done

1. **`SNYK_TOKEN` secret** (Settings → Secrets and variables → Actions, or
   `gh secret set SNYK_TOKEN`). Without it the scan skips and the check shows
   green — a missing config, not a clean bill of health.
2. **Snyk GitHub App** — optional. Adds PR comments and automatic fix PRs on top
   of the check the workflow already provides. Install: listing → Install →
   this repo. The install preview is the only place that shows the scopes the
   app will ask for; it is empty in the public listing payload, so I'm not
   stating them.

## State, measured rather than assumed

The only Snyk run so far (`47451814393`, PR #6, `pull_request`) **skipped**:
its log shows `SNYK_TOKEN is not set` and no scan ever ran. That green check
means "not configured", not "clean" — and the workflow is not on `main`, so
nothing is scanning at all today.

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