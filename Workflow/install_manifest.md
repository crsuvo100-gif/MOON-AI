# Install manifest — current 20 recommended Apps for `crsuvo100-gif/MOON-AI`

Decision list built from the current 20 recommended Apps captured in `marketplace.csv` /
`apps.csv`. The 20 recently added Actions are source-cloned in `downloads/source/`; the
4 legacy app sources (Pull Request Size, Ranger, Octobox, LaunchDarkly agent) are retained
but are not part of the current 20. **Nothing here is installed yet** — this is what to
install, in what order.

## Why I can't press Install for you

- Installing a Marketplace GitHub App or OAuth app is an **account authorization**: you open
  the listing, press Install, pick the repositories, and approve permission scopes on the
  vendor's page. No API and no `gh` subcommand does that on a third party's behalf.
- The GitHub token on this machine (`gh`, account `crsuvo100-gif`) is a user token;
  `GET /user/installations` is even rejected for it (403 — it requires an App-authorized
  token), so I can't read or modify your installed apps either.
- Blanket-installing 20 apps would hand 20 third parties access to a public repo, several of
  them paid or org-wide. That needs your pick, one app at a time.

## Verified installed state (repo level)
- Check runs on `main`: only `github-actions` (10 runs) — no third-party app has ever
  posted a check on this repo.
- Authors on the last 100 PRs: only `crsuvo100-gif` — no app bot (dependabot, codecov, etc.).
- No app config files at the root (`.snyk`, `sonar-project.properties`, `.coderabbit.yaml`).
- This does **not** prove an app is uninstalled account-wide: it could be installed on
  other repos, or on `MOON-AI` with "No repositories selected".
- Account-wide list needs your sign-in: `github.com/settings/installations` (GitHub Apps)
  and `github.com/settings/applications` (OAuth apps). From here `gh /user/installations`
  returns 403 (requires an App-authorized token).

## Start with these 3

| App | Why |
|---|---|
| [CodeRabbit](https://github.com/marketplace/coderabbitai) | PR-level reviews on a Python/agent codebase; catches what CI misses |
| [SonarQube Cloud](https://github.com/marketplace/sonarcloud) | Quality gate + complexity/dead-code metrics for the monorepo |
| [Snyk](https://github.com/marketplace/snyk) | Dependency + container CVE scanning, with fix PRs on top of Dependabot |

## Also in the current 20

| App | Note |
|---|---|
| GitGuardian | Secret scanning and pre-commit alerts; complements GitHub secret scanning |
| CircleCI, Google Cloud Build, Travis CI, Azure Pipelines, Azure Pipelines (OAuth), AWS Connector, Codemagic CI/CD | CI/CD providers; only add if you actually use that provider. They duplicate GitHub Actions for this repo. |
| Atlassian/Jira, Slack + GitHub, Linear, Linear Code, Azure Boards, Shopify | Product integrations; add only when that tool is in the workflow. |
| Render, Lovable, OpenCode Copilot | Dev/editor tools, not repo workflow gates; check repo-access scope before granting. |

The older 35-listing "skip" table (Imgbot, DeepScan, CodeFactor, Depfu, CodeScene,
boss-bounty, vuegg, todo, utterances, etc.) is superseded — those are no longer in the
current 20 Apps.

## Vendored source (downloadable, no install needed to use)

The current 20 Apps have no public app source: they are SaaS/OAuth integrations. The only
repo links surfaced are an org profile (`circleci-public`) and an unrelated upstream editor
repo (`anomalyco/opencode`, 803 MB). So `downloads/index.csv` gives every current App
`verdict=skip` with `artifact=none - SaaS/OAuth app: no public source`; the two with a surfaced
repo link carry the org-profile or upstream-editor reason instead.

Separately, the **legacy** 4 listings in the earlier 35-app archive are open source with a
public repo that is the app itself. Their source is cloned at `downloads/source/<slug>/` at a
pinned commit — 34 MB total:

| App | Repo | Commit | Size | License |
|---|---|---|---:|---|
| [Pull Request Size](https://github.com/marketplace/pull-request-size) | `noqcks/pull-request-size` | `c0c77afca5` | 2 MB | LICENSE |
| [Ranger](https://github.com/marketplace/ranger) | `reporanger/ranger` | `3a8de41c03` | 8 MB | LICENSE |
| [Octobox](https://github.com/marketplace/octobox) | `octobox/octobox` | `404c31c89a` | 24 MB | LICENSE.txt |
| [LaunchDarkly agent](https://github.com/marketplace/launchdarkly-agent) | `launchdarkly/launchdarkly-github-agent` | `6bee872217` | 2 MB | LICENSE.md |

The 20 current Actions are also source-cloned in `downloads/source/` (1.2 GiB total); see
`downloads/actions.csv` and `downloads/SOURCES.md`. Full table, including per-app install
counts and which list each app came from: `downloads/index.csv`.
Nothing here is installed on the repo.

## Install checklist (per app, ~1 minute)

1. Open the listing URL in the table.
2. Click **Install** (GitHub App) or **Authorize** (OAuth app).
3. Choose **Only select repositories** → `MOON-AI`. Never *All repositories*.
4. Read the permission list; keep the minimum (usually read contents, pull requests, checks).
5. Add config files (`.github/workflows/*.yml`, `.snyk`, `sonar-project.properties`) only after the app is installed and `MOON-AI` is selected.
6. Verify under **Settings → Applications → Installed GitHub Apps** that only `MOON-AI` is ticked.

## Zero third-party install (already wired into the repo)

- **Dependabot** — added as `.github/dependabot.yml`: weekly pip + Actions updates,
  grouped minor/patch, major bumps kept separate, max 5 open PRs.
- **CodeQL** — added as `.github/workflows/codeql.yml`: Python analysis on push/PR to
  `main` plus a weekly Monday cron, uploads to security tab. Free on this public repo.
- **Secret scanning + push protection** — repo Settings → Code security (not a file; needs one click).

Say which apps you want and I'll add their config/workflow files and run the checks locally before committing anything.
