# Install manifest — current 20 recommended Apps for `crsuvo100-gif/MOON-AI`

Decision list built from the current 20 recommended Apps captured in `marketplace.csv` /
`apps.csv`. The 20 recently added Actions are source-cloned locally into
`downloads/source/` (1.2 GiB, gitignored — records in `downloads/actions.csv` /
`downloads/SOURCES.md`); the 4 legacy app sources (Pull Request Size, Ranger, Octobox,
LaunchDarkly agent) are retained but are not part of the current 20.

**Counts, deduped by slug:** Recommended Apps 20 entries / 20 unique slugs; recently added
Actions 20 entries / 20 unique slugs; union 40 / 40; overlap 0. Serving the Recommended
Apps for the install decision; the Actions are source-cloned, not install candidates.
No slug is in both lists, so 20 + 20 = 40 is the true union — do not add them as if the
overlap were non-zero.

## Current state — 2026-12-12T18:20Z (commit `bab8253`)

- **Snyk is retired.** `.github/workflows/snyk.yml` is deleted; `.github/workflows/dependency-scan.yml`
  replaces it: `pip-audit==2.10.1` on `requirements.txt` (blocking) and `requirements-optional.txt`
  (advisory), Trivy `HIGH,CRITICAL` with `ignore-unfixed` on the built `moon-ai:scan` image
  (advisory, not a gate). No secret, no Marketplace app, no SARIF upload.
- `Workflow/onboard.py` re-derived its config-path list; `--check` no longer expects `snyk.yml`.
- `gh secret list` is empty, so the Snyk job could never run without a credential the agent does
  not have. The replacement needs none, so `main` can be green without one.

**Live state (re-measured 2026-12-10T22:33Z):**
- `gh secret list` is empty — there are no repository secrets at all, so Snyk cannot scan.
- Snyk run 48644129616 (push to `main`, 2026-12-10T20:48Z) has a single job, `Scan (dependencies
  + image)`, and every step is **skipped** because `SNYK_TOKEN` is absent. A skipped job reports
  `success`: that green is a skip, not a clean bill of health, and there is no third-party check
  run or status on `main` now.
- Behaviour changed in this commit: `snyk.yml` now **fails** on a push to `main` and on the weekly
  schedule when the secret is missing, while pull requests and manual dispatches still warn and
  skip. `main` is red on that check until the secret exists — deliberately.
- **Measured on the pushed commit `a725c86` (2026-12-10T22:37Z):** `MOON CI` 48664172041 →
  success; `Pyrefly Type Check` → success; `Snyk` 48664172032 → failure, with
  `::error title=Snyk not configured::SNYK_TOKEN is missing, so the scan did not run (main push
  or weekly schedule)…` and a step summary saying the scan did not run. Check runs on that SHA:
  `build`, `catalogue`, `typecheck`, `Analyze (python)`, `Analyze (javascript-typescript)`,
  `Analyze (actions)`, `secrets` = success; `Scan (dependencies + image)` = failure, and it is
  deliberately **not** in the required list, so the push is not blocked. Every later doc-only
  push reproduces this pattern (Snyk red by design, MOON CI green).
- Branch protection on `main` is now configured: required checks `build`, `catalogue`, `typecheck`,
  `Analyze (python)`, `Analyze (javascript-typescript)`, `Analyze (actions)`, `secrets`;
  `strict=false`, `enforce_admins=false` (direct pushes by the owner still work), no PR review
  required, force-push and deletion disabled. `Scan (dependencies + image)` is intentionally not
  required yet; add it once the secret exists.
- CodeQL default setup is on for 5 languages (the `Analyze (…)` jobs on `main`, all success) and
  there is no custom `codeql` workflow, so the native setup is the single scanner path.
- Snyk's last repo-level evidence remains merged PR #20 (`security/snyk (crsuvo100-gif)` commit
  status, FAILURE, "2 tests have failed", 2026-12-07T21:03:04Z on head `9a4f1e36e6bc`). Its
  current installation cannot be re-confirmed from repo evidence — re-check
  github.com/settings/installations. The other 19 Apps have no repo-level evidence either.
- This manifest is what to click/confirm, in order.

## Why I can't press Install for you

- Installing a Marketplace GitHub App or OAuth app is an **account authorization**: you open
  the listing, press Install, pick the repositories, and approve permission scopes on the
  vendor's page. No API and no `gh` subcommand does that on a third party's behalf.
- The GitHub token on this machine (`gh`, account `crsuvo100-gif`) is a user token;
  `GET /user/installations` is even rejected for it (403 — it requires an App-authorized
  token), so I can't read or modify your installed apps either.
- Blanket-installing the 20 would hand 20 third parties access to a public repo, several of
  them paid or org-wide. That needs your pick, one app at a time.

## Verified installed state (repo level)

- Check runs on `main` HEAD `8b5d731` (measured 2026-12-12T17:27Z): 8, all from the
  `github-actions` app — `Analyze (python)`, `Analyze (actions)`,
  `Analyze (javascript-typescript)` (default-setup CodeQL), plus this repo's
  `build`, `typecheck`, `secrets`, `catalogue` and the Snyk job. The Snyk job is
  `failure` by design (no `SNYK_TOKEN`; see below). No third-party app has posted a
  check run here — no CodeRabbit, SonarQube, or Snyk-app checks.
- Historical evidence on merged PR #20 head `9a4f1e36e6bc`: one third-party **commit status** —
  Snyk (`security/snyk (crsuvo100-gif)`), FAILURE, "2 tests have failed", created
  2026-12-07T21:03:04Z (target: Snyk PR-check page). That is repo-level evidence the Snyk
  GitHub App was installed with access to MOON-AI; no equivalent status appears on `main` since.
  I did not install it; the account-wide list still needs your sign-in.
- Authors on the last 100 PRs: only `crsuvo100-gif` — no app bot (dependabot, codecov, etc.).
- A `sonar-project.properties` scaffold is in the root (project key/org empty; fill them from the SonarCloud project after it exists). No `.snyk` or `.coderabbit.yaml`.
- This does **not** prove an app is uninstalled account-wide: it could be installed on
  other repos, or on `MOON-AI` with "No repositories selected".
- Account-wide list needs your sign-in: `github.com/settings/installations` (GitHub Apps)
  and `github.com/settings/applications` (OAuth apps). From here `gh /user/installations`
  returns 403 (requires an App-authorized token).

## Next clicks / already wired (the first three)

| # | App | Bucket | What you'll approve / do |
|---|---|---|---|
| 1 | [CodeRabbit](https://github.com/marketplace/coderabbitai) | needs-app-install | Listing → Install → **Only select repositories** → MOON-AI → approve. Scopes are shown in the install preview, not in the public payload; read them before approving. |
| 2 | [SonarQube Cloud](https://github.com/marketplace/sonarcloud) | needs-app-install | Same click path; approve only the scopes you want. It needs a SonarQube project/account; the `sonar-project.properties` scaffold is in the repo — fill the project key/org after the SonarCloud project exists. |
| 3 | [Snyk](https://github.com/marketplace/snyk) | retired — replaced by `dependency-scan.yml` | No install click. The app was live (PR #20 evidence above); its workflow is deleted and replaced by the token-free `pip-audit` + Trivy scan. Nothing to add, nothing to click. |

Dependabot and CodeQL are wired (CodeQL via default setup, no custom workflow); secret scanning is a native repo capability, and push protection is a setting to enable. No third-party click is needed.

## Zero third-party install (native, already covered)

| Native path | Why it's enough | What to do |
|---|---|---|
| Dependabot | `.github/dependabot.yml` already has a `pip` entry (`requirements.txt`) plus a `github-actions` entry; GitHub's free supply-chain coverage includes Dependabot alerts/security updates. | Keep it; enable security updates if the repo setting is off. No third-party scanner. |
| CodeQL | GitHub default code-scanning setup (Python, Actions/JS/TS) is configured and green: on `main` it runs `Analyze (python)`, `Analyze (javascript-typescript)` and `Analyze (actions)` (2026-12-10). It needs no third-party app or token, and a custom workflow is deliberately not used because advanced SARIF uploads are rejected while default setup is enabled. | Keep it; no third-party app. |
| Secret scanning + push protection | GitHub native secret scanning (free for public repos) plus push protection; Snyk's secret scanning is not a second coverage layer. The `gitleaks` job in `ci.yml` is an existing CI config, not an app install. | Enable push protection in repo settings; no app install (gitleaks stays a CI job). |

Snyk is retired, so there is no install click or secret for it: the app existed at last
evidence (PR #20, `security/snyk` status FAILURE on head `9a4f1e36e6bc`, 2026-12-07T21:03:04Z)
and its workflow has been replaced by the token-free `dependency-scan.yml`.

## Vendored source (downloadable, no install needed to use)

The 20 current Apps have no public app source: they are SaaS/OAuth or private-repo integrations. The only
**public/standalone** repo links surfaced are an org profile (`circleci-public`) and an unrelated upstream editor
repo (`anomalyco/opencode`, 803 MB); six additional entries list private app repositories that are not public or cloned. `downloads/index.csv` is the clone decision table: all 20 current Apps are `skip` for
cloning; the six private entries carry private-repo notes, and the two public entries carry the org-profile or
upstream-editor notes. CodeRabbit/SonarQube need an install click
and Snyk is retired — see the next section. **No current App is vendored.**

The 4 legacy app sources are vendored at pinned commits, retained for the older archive
(not part of the current 20). Their source is present in this working tree as **clones at
pinned commits** (verified: `git rev-parse HEAD` and `git ls-files | wc -l` match the table),
but `.gitmodules` is absent, so a fresh clone will not fetch them. They are local clones, not
deployments, and 34 MB total.

| Legacy app | Repo | Commit | Files | Size | License |
|---|---|---|---:|---:|---|
| Pull Request Size | `noqcks/pull-request-size` | `c0c77afca50e7d5ba7d2787f3ca646b4d21f6cde` | 45 | 1.5M | LICENSE |
| Ranger | `reporanger/ranger` | `3a8de41c03b2b0620b4ec4122e821a57993a3caa` | 68 | 7.6M | LICENSE |
| Octobox | `octobox/octobox` | `404c31c89a77301efc1d3aa04ec44be7b94c55d7` | 1972 | 24M | LICENSE.txt |
| LaunchDarkly agent | `launchdarkly/launchdarkly-github-agent` | `6bee872217759348fa5da96484f86d0d0208486a` | 60 | 1.2M | LICENSE.md |

Working-tree files exclude `.git`; sizes are `du -sh` of the full clone (including `.git`).
The 20 recent Actions are separate shallow clones with their own pins and records; see
`downloads/SOURCES.md` / `downloads/actions.csv` (20 entries, 20 unique slugs, 1.2 GiB
local, gitignored).

## All 20 recommended Apps — per-row artifact / absence

`downloads/index.csv` is the clone decision table for the 20 current Apps: all 20 are `skip`
for cloning because none has a standalone public source; the six private entries carry private-repo notes,
and the two public entries carry the org-profile or upstream-editor notes. It is not the onboarding verdict table — this
table is. All 20 came from the **recommended** list. `none - ...` is the absence reason: these
are SaaS/OAuth/private-repo integrations with no public app source to clone, so there is no
artifact path to resolve. CodeRabbit and SonarQube are the two install clicks; the other 18 are skipped for the reason shown. The authoritative
per-listing record is `Workflow/marketplace.csv` (40 rows); this table is the readable
projection for the 20 App rows.

<details>
<summary>20 rows — all recommended Apps</summary>

| App (slug) | Artifact / absence | Verdict | Why |
|---|---|---|---|
| [Render](https://github.com/marketplace/render) (`render`) | `none - SaaS/OAuth app: no public source` | skip | Dev/editor tool, not a repo workflow gate; check repo-access scope before granting. |
| [LovableBot](https://github.com/marketplace/lovablebot) (`lovablebot`) | `none - SaaS/OAuth app: no public source` | skip | Dev/editor tool, not a repo workflow gate; check repo-access scope before granting. |
| [OpenCode](https://github.com/marketplace/opencode-copilot) (`opencode-copilot`) | `none - public upstream repo anomalyco/opencode (~803 MB); not a standalone app source` | skip | Public upstream repo is the OpenCode editor, not MOON-AI app source; not a repo workflow gate. |
| [GitGuardian](https://github.com/marketplace/gitguardian) (`gitguardian`) | `none - SaaS/OAuth app: no public app source` | skip | Native GitHub secret scanning + push protection already covers it; a second secret scanner would duplicate the signal. |
| [Google Cloud Build](https://github.com/marketplace/google-cloud-build) (`google-cloud-build`) | `none - SaaS/OAuth app: no public app source` | skip | CI/CD provider; GitHub Actions already runs this repo's pipeline. Add only if you adopt it. |
| [CircleCI](https://github.com/marketplace/circleci) (`circleci`) | `none - GitHub org profile (circleci-public), not an application repository` | skip | CI/CD provider; org profile is not app source. Add only if you adopt CircleCI. |
| [Atlassian](https://github.com/marketplace/jira-software-github) (`jira-software-github`) | `none - SaaS/OAuth app: no public app source` | skip | Product integration; add only when Jira is in the workflow. |
| [Slack + GitHub](https://github.com/marketplace/slack-github) (`slack-github`) | `none - SaaS/OAuth app: no public app source` | skip | Product integration; add only when Slack notifications are wanted. |
| [CodeRabbit](https://github.com/marketplace/coderabbitai) (`coderabbitai`) | `none - SaaS/OAuth app: no public source` | needs-app-install | PR-level reviews; next click: listing → Install → MOON-AI → approve. |
| [Azure Pipelines](https://github.com/marketplace/azure-pipelines) (`azure-pipelines`) | `none - SaaS/OAuth app: no public app source` | skip | CI/CD provider; GitHub Actions already runs this repo's pipeline. Add only if you adopt it. |
| [Travis CI](https://github.com/marketplace/travis-ci) (`travis-ci`) | `none - SaaS/OAuth app: no public app source` | skip | CI/CD provider; GitHub Actions already runs this repo's pipeline. Add only if you adopt it. |
| [SonarQube Cloud](https://github.com/marketplace/sonarcloud) (`sonarcloud`) | `none - SaaS/OAuth app: no public app source` | needs-app-install | Quality gate + complexity/dead-code; next click: same install path; the `sonar-project.properties` scaffold is in the repo — fill the project key/org after the SonarCloud project exists. |
| [Linear](https://github.com/marketplace/linear) (`linear`) | `none - SaaS/OAuth app: no public source` | skip | Product integration; add only when Linear is in the workflow. |
| [Linear Code](https://github.com/marketplace/linear-code) (`linear-code`) | `none - SaaS/OAuth app: no public source` | skip | Product integration; add only when Linear is in the workflow. |
| [AWS Connector for GitHub](https://github.com/marketplace/aws-connector-for-github) (`aws-connector-for-github`) | `none - SaaS/OAuth app: no public app source` | skip | CI/CD provider; GitHub Actions already runs this repo's pipeline. Add only if you adopt it. |
| [Codemagic CI/CD](https://github.com/marketplace/codemagic-ci-cd) (`codemagic-ci-cd`) | `none - SaaS/OAuth app: no public app source` | skip | CI/CD provider; GitHub Actions already runs this repo's pipeline. Add only if you adopt it. |
| [Snyk](https://github.com/marketplace/snyk) (`snyk`) | `none - SaaS/OAuth app: no public app source` | retired | Workflow deleted and replaced by `.github/workflows/dependency-scan.yml` (pip-audit + Trivy, no token). Last evidence: app live on PR #20, `security/snyk` status FAILURE on head `9a4f1e36e6bc`, 2026-12-07T21:03:04Z. No install click. |
| [Shopify](https://github.com/marketplace/shopify-online-store) (`shopify-online-store`) | `none - SaaS/OAuth app: no public app source` | skip | Product integration; add only when Shopify is in the workflow. |
| [Azure Boards](https://github.com/marketplace/azure-boards) (`azure-boards`) | `none - SaaS/OAuth app: no public app source` | skip | Product integration; add only when Azure Boards is in the workflow. |
| [Azure Pipelines (OAuth)](https://github.com/marketplace/azure-pipelines-oauth) (`azure-pipelines-oauth`) | `none - SaaS/OAuth app: no public source` | skip | CI/CD provider; GitHub Actions already runs this repo's pipeline. Add only if you adopt it. |

</details>

## Install scopes for the two pending clicks

Read from each listing's `permissionsData` (not inferred from the app name):

| App | Scopes it will ask for |
|---|---|
| CodeRabbit (`coderabbitai`) | Repository read: actions, discussions, merge queues, metadata. Repository write: checks, code, commit statuses, issues, pull requests, workflows. Organization read: members. |
| SonarQube Cloud (`sonarcloud`) | Repository read: code, metadata. Repository write: checks, commit statuses, pull requests, security events. Organization read: members, organization copilot seat management. User read: email addresses. |

The install path for both is the same: listing → **Install** → **MOON-AI** → approve the repository/org access and the scopes above. Refuse any scope not listed here; do not grant org-wide access for a repo-level review.

The older 35-listing "skip" table (Imgbot, DeepScan, CodeFactor, Depfu, CodeScene,
boss-bounty, vuegg, todo, utterances, etc.) is superseded — those are no longer in the
current 20 Apps.

## Install checklist (for the two installs)

1. Open the listing URL in the table.
2. Click **Install** (GitHub App) or **Authorize** (OAuth app).
3. Choose **Only select repositories** → `MOON-AI`. Never *All repositories*.
4. Read the permission list; keep the minimum (usually read contents, pull requests, checks).
5. Add any remaining app-specific config (`.github/workflows/*.yml`, `.snyk`) only after the app is installed and `MOON-AI` is selected; the `sonar-project.properties` scaffold is already in the repo and inert until SonarQube exists.
6. Verify under **Settings → Applications → Installed GitHub Apps** that `MOON-AI` is ticked (and no other repos, unless you intend it).

No Snyk steps: the scan is automatic (`dependency-scan.yml`) and needs no credential, so
there is nothing to set and nothing to click for it.

## Decisions

- **Snyk was retired on 2026-12-12** instead of left fail-closed. Its blocker was a
  secret nobody had, and a job that is red only because a credential is missing trains
  people to re-run past red. `dependency-scan.yml` needs no credential, so the same
  guarantee — a real scan, not a skip — is available without one. Core requirements still
  gate; the optional extras and the container image are advisory (the conservative side
  of the old warn/skip split).
- **No `.coderabbit.yaml` and no filled Sonar project key/org yet.** Both are
  app/project-specific; config added before the app exists can change review or
  analysis behavior silently. They get added right after the click, when the values
  are known.
- **The two installs were not attempted by automation.** GitHub exposes no endpoint a
  PAT or app token can use to grant a Marketplace app installation (403 without the
  owner's browser authorization), and the scopes must be reviewed by the account
  owner. The agent prepares, measures, and verifies; the owner clicks. Nothing here
  is reported as installed.

## Status

### After the fix (commit `6989765`, run `48997645826`)

- The red `build` job in the previous measurement was ruff `F401` in the new MCP file
  (unused `import os`) — a defect I introduced, not the vendored sources. Fixed together
  with two more ruff findings in `Workflow/onboard.py` (`F841`, `E713`) and the
  `.gitmodules` registration, in `6989765`.
- Re-run on `6989765`: `build` success, `catalogue` success, `secrets` success, and
  zero `No url found for submodule path` warnings (run `48997645826`). The checkout
  warning is gone with the `.gitmodules` entries.
- `python3 Workflow/onboard.py --check` on `6989765`: `defects: 0`, exit 0.
- MCP smoke: handshake ok, tools `onboarding_status`, `onboarding_clicks`,
  `onboarding_blocked`, `onboarding_manifest`.
- Still on you, unchanged: the two install clicks (CodeRabbit, SonarQube). The scan needs
  no secret and no app, so nothing else is blocked.

## Delivery re-measurement (historical: 2026-12-12T17:27Z, commit `8b5d731`; Snyk retired after this commit)

- Re-measured on the pushed commit `8b5d731`: CI run `49000545278` success
  (`build`, `catalogue`, `secrets`), and the Snyk workflow run `49000545281` failure at
  2026-12-12T16:55:43Z. The Snyk failure is the designed failure mode: no `SNYK_TOKEN`
  (`gh secret list` is empty), so the job exits 1 on the main push with
  `::error title=Snyk not configured::` and a step summary saying the scan did not run
  ("No `SNYK_TOKEN` secret, so no scan ran — not a clean bill of health"). PR/dispatch
  still warn and skip. This is wired-but-blocked (state 2), not a broken workflow, and
  not a clean bill of health. 8 check runs on this SHA, all from `github-actions`.
- The earlier block (`84fae13`, 2026-12-12T16:40Z, `MOON CI`/`Pyrefly Type Check` green
  and `Snyk` red) is historical and superseded by this one; nothing in it is retracted
  except the SHA and timestamps, which moved on with three further commits.
- The commit that adds this note (`357dfc4`) is doc-only: CI run `49004031985` on it
  shows the same 7 green jobs plus the designed `Snyk` red (`49004031969`), so the
  doc-only commit is verified without re-stamping the measurement.
- `python3 Workflow/onboard.py` (full, writes `Workflow/onboard_report.json`): exit 0,
  defects 0. Reports 20 recommended Apps / 20 recently-added Actions / union 40 / overlap 0,
  20/20 current Action pins verified against the real tree, 4/4 legacy pins verified,
  5 manifest tables with 0 ragged rows.
- Stale output removed: `Workflow/downloads/archive/` (100K: `manifest.json` plus 15
  retired listing snapshots — boss-bounty, codefactor, codescene, datree, deepscan,
  depfu, html-css-to-image, imgbot, launchdarkly-agent, octobox, pull-request-size,
  ranger, todo, utterances, vuegg). Its own header says these listings "moved out of
  apps/ when the 20 current recommended listings were refreshed"; nothing in the repo
  referenced them, and `apps.csv`/`index.csv` already carry all 20 current rows. They
  were listing metadata, not vendored source — the 4 legacy clones remain in
  `downloads/source/` at their pins (45/68/1972/60 files), so nothing claimed in the
  manifest was destroyed.
- New: `Workflow/onboard.py` (verifier/regenerator, `--check` read-only) and
  `app/mcp_servers/onboarding_mcp.py` (stdio MCP server with `onboarding_status`,
  `onboarding_clicks`, `onboarding_blocked`, `onboarding_manifest`; handshake and tool
  list verified). The MCP server reports counts and defects from `onboard_report.json`
  and never states an install happened.
- `.gitmodules` added for the 4 legacy gitlinks (launchdarkly-github-agent, octobox,
  pull-request-size, ranger) using the URLs already recorded in
  `downloads/SOURCES.md` / `source_index.csv`. This was a pre-existing repo defect:
  the gitlinks existed with no submodule entries, so every CI checkout emitted
  `fatal: No url found for submodule path 'Workflow/downloads/source/launchdarkly-agent'`.
  Submodules are not initialized by checkout, so this removes the warning without
  changing what CI fetches.
- Not done by the agent, and not claimed: no Marketplace install click. CodeRabbit and
  SonarQube still need the user's click; Snyk needs nothing (retired).

The manifest, `Workflow/README.md`, `downloads/README.md`, `downloads/SOURCES.md`,
`downloads/source/_pins.json`, `Workflow/onboard.py`, `Workflow/onboard_report.json`,
`app/mcp_servers/onboarding_mcp.py`, `.github/workflows/dependency-scan.yml`, the
removal of `.github/workflows/snyk.yml`, and the removal of
`Workflow/configs/hosted/README.md` are the complete change set. The only actions for you are the two install
clicks (CodeRabbit, SonarQube). Snyk needs none: retired, replaced by `dependency-scan.yml`.