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
would conflict as a required check. Container image scanning is covered by Trivy
in `image-scan.yml` (advisory, schedule/manual only); the dependency gate is
`pip-audit`. Snyk itself is retired — no app, no `SNYK_TOKEN`, no SARIF upload.

## Config-only — files that exist, activate once the app/credential does

| File | Why it's here |
|---|---|
| `.github/workflows/dependency-scan.yml` | Token-free replacement for the retired Snyk workflow: `pip-audit` on `requirements.txt` (blocking) and `requirements-optional.txt` (advisory), a fast job that is safe to cancel on push. |
| `.github/workflows/image-scan.yml` | Builds the image and runs Trivy (advisory, `exit-code: 0`) on the weekly schedule/manual only; own concurrency group with `cancel-in-progress: false` so a push cannot kill the build. |
| `.github/dependabot.yml` | Already valid at the path Dependabot reads; no app needed to run. |

`.snyk` is deliberately absent: there are no ignores/regards to justify one
yet. Add it when the first real "won't fix" appears. Snyk itself is retired — no app,
no `SNYK_TOKEN`, no SARIF upload; nothing here configures an app that is not installed.

## Needs your account — not done, and not claimed done

1. **CodeRabbit** (`coderabbitai`) — install → **Only select repositories** →
   MOON-AI → approve. Scopes appear in the install preview, which is the only
   place they are shown.
2. **SonarQube Cloud** (`sonarcloud`) — same click path; approve only the scopes
   you want. It needs a SonarQube project/account; fill the `sonar-project.properties`
   keys after the project exists.

Snyk needs neither: the app and its workflow are retired, so there is no token to set.

## State, measured rather than assumed

The retired `snyk.yml` was red on pushes and on the weekly schedule solely
because `SNYK_TOKEN` was unset (e.g. run `47531978040` on `main`): a missing
credential, not a vulnerability signal, and nothing was scanning. Retirement
landed 2026-12-12 in PR #26 — `snyk.yml` is deleted and no secret is referenced
anywhere in CI.

## Blocked on a credential

Nothing. Every remaining item is either a secret you own or a click you make.

## Not part of this setup

`Workflow/` (untracked, 35 archived listings) is a catalogue, not an adopted
setup: Imgbot, utterances, todo and boss-bounty do nothing for a Python/Docker
repo, and two of the listed apps duplicate native coverage. Nothing there is
installed and nothing there is needed.