# Install manifest — Marketplace apps for `crsuvo100-gif/MOON-AI`

Decision list built from the 35 archived listings in `apps.csv`. **Nothing here is installed yet** — this is what to install, in what order.

## Why I can't press Install for you

- Installing a Marketplace GitHub App or OAuth app is an **account authorization**: you open the listing, press Install, pick the repositories, and approve permission scopes on the vendor's page. No API and no `gh` subcommand does that on a third party's behalf.
- The GitHub token on this machine (`gh`, account `crsuvo100-gif`) is a user token; `GET /user/installations` is even rejected for it (403 — it requires an App-authorized token), so I can't read or modify your installed apps either.
- Blanket-installing 35 vendors would hand 35 third parties access to a public repo, several of them paid or org-wide. That needs your pick, one app at a time.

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

## Then these, if you want more (free/low friction)

| App | Why |
|---|---|
| [GitGuardian](https://github.com/marketplace/gitguardian) | Secret scanning and pre-commit alerts; overlaps GitHub secret scanning |
| [Imgbot](https://github.com/marketplace/imgbot) | Keeps gifs/ and docs assets from ballooning |
| [Pull Request Size](https://github.com/marketplace/pull-request-size) | Forces small PRs on a repo rewritten this often |
| [CodeScene](https://github.com/marketplace/codescene) | Code-health hotspots on a large, long-lived codebase |

## Skip — and why

| App | Why |
|---|---|
| [DeepScan](https://github.com/marketplace/deepscan) | JavaScript-focused; the core is Python |
| [CodeFactor](https://github.com/marketplace/codefactor) | Style/complexity report mostly redundant with ruff + Sonar |
| [Depfu](https://github.com/marketplace/depfu) | Duplicates Dependabot |
| [Travis CI](https://github.com/marketplace/travis-ci) | Redundant with the existing .github/workflows/ci.yml |
| [CircleCI](https://github.com/marketplace/circleci) | Second CI provider |
| [Google Cloud Build](https://github.com/marketplace/google-cloud-build) | Only if you deploy to Cloud Run/GKE |
| [AWS Connector for GitHub](https://github.com/marketplace/aws-connector-for-github) | Cloud IAM wiring, not a workflow upgrade |
| [Azure Pipelines](https://github.com/marketplace/azure-pipelines) | Second CI provider |
| [Azure Pipelines (OAuth)](https://github.com/marketplace/azure-pipelines-oauth) | Legacy OAuth app, superseded by the GitHub App |
| [Codemagic CI/CD](https://github.com/marketplace/codemagic-ci-cd) | Mobile-only CI unless you ship iOS/Android |
| [Render](https://github.com/marketplace/render) | Hosting platform, not a workflow app |
| [LovableBot](https://github.com/marketplace/lovablebot) | Frontend generator, not a repo tool |
| [OpenCode](https://github.com/marketplace/opencode-copilot) | Editor agent; check before granting repo access |
| [Atlassian](https://github.com/marketplace/jira-software-github) | Issue tracker; needs org/team setup |
| [Slack + GitHub](https://github.com/marketplace/slack-github) | Notifications only; useful later, not now |
| [Linear](https://github.com/marketplace/linear) | Issue tracker integration |
| [Linear Code](https://github.com/marketplace/linear-code) | Linear-driven review; only with Linear in the loop |
| [Azure Boards](https://github.com/marketplace/azure-boards) | Azure DevOps work items |
| [Shopify](https://github.com/marketplace/shopify-online-store) | E-commerce integration, unrelated |
| [boss-bounty](https://github.com/marketplace/boss-bounty) | Bounties for issues |
| [Ranger](https://github.com/marketplace/ranger) | Unrelated utility |
| [Datree](https://github.com/marketplace/datree) | Kubernetes policy/CI config check — only if you ship to a cluster |
| [Octobox](https://github.com/marketplace/octobox) | Issue-triage dashboard; largely superseded by native GitHub issue views |
| [vuegg](https://github.com/marketplace/vuegg) | Vue scaffolding generator |
| [todo](https://github.com/marketplace/todo) | Task management app |
| [utterances](https://github.com/marketplace/utterances) | Comment widget for sites |
| [HTML/CSS to Image](https://github.com/marketplace/html-css-to-image) | Image rendering utility |
| [LaunchDarkly agent](https://github.com/marketplace/launchdarkly-agent) | Feature-flag agent, org-level and usually paid |

## Vendored source (downloadable, no install needed to use)

4 of the 35 listings are open source with a public repo that is the app itself, so their source is cloned at
`downloads/source/<slug>/` at a pinned commit — 36 MB total. The other 31 have no public source; `downloads/index.csv`
marks each row `none - SaaS/OAuth app: install click only`, which is the accurate status, not a gap.

| App | Repo | Commit | Size | License |
|---|---|---|---:|---|
| [Pull Request Size](https://github.com/marketplace/pull-request-size) | `noqcks/pull-request-size` | `c0c77afca5` | 2 MB | LICENSE |
| [Ranger](https://github.com/marketplace/ranger) | `reporanger/ranger` | `3a8de41c03` | 8 MB | LICENSE |
| [Octobox](https://github.com/marketplace/octobox) | `octobox/octobox` | `404c31c89a` | 24 MB | LICENSE.txt |
| [LaunchDarkly agent](https://github.com/marketplace/launchdarkly-agent) | `launchdarkly/launchdarkly-github-agent` | `6bee872217` | 2 MB | LICENSE.md |

Full table, including per-app install counts and which list each app came from: `downloads/index.csv`.
Notes and refresh commands: `downloads/README.md`, `downloads/SOURCES.md`. Nothing here is installed on the repo.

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
