# MOON-AI / Marketplace workflow capture

Download and index the GitHub Marketplace apps and actions named by the **"Recommended"** and **"Recently added"**
lists at <https://github.com/marketplace>. The capture is in [`marketplace.csv`](../marketplace.csv) and the
per-item records are under [`../apps/`](../apps) and [`../actions/`](../actions).

## What is here

| Item | Count | Notes |
|---|---:|---|
| Recommended **Apps** | 20 | Marketplace listings; 0 of them are vendored app sources |
| Recently added **Actions** | 20 | Public source repositories, shallow-cloned into `downloads/source/` |
| **Total listings captured** | **40** | 20 Apps + 20 Actions; no overlap |
| Action source clones | 20 | `downloads/source/<slug>/`, ~1.2 GiB on disk |
| Legacy app sources retained | 4 | `downloads/source/<slug>/`, 34 MB (PR Size, Ranger, Octobox, LaunchDarkly agent) |
| Current app source clones | **0** | All 20 Apps are SaaS/OAuth or private-repo integrations; no standalone public app source to clone |

The 20 Apps are integration/OAuth products (Render, Lovable, OpenCode Copilot, GitGuardian, Google Cloud Build,
CircleCI, Jira, Slack, CodeRabbit, Azure Pipelines, Travis CI, SonarCloud, Linear, Linear Code, AWS, Codemagic,
Snyk, Shopify, Azure Boards, Azure Pipelines OAuth). The 20 Actions are GitHub Actions tools (quality, security,
AI review, performance, docs, dependency and release tooling).

`marketplace.csv` has the authoritative 40-row capture: list, slug, name, listable type, owner, categories,
description, installation count, verification status, page URL, repository URL, repository visibility, stars,
latest release, default branch, source updated date, and source repo metadata when available.

## Files

| Path | What |
|---|---|
| `marketplace.csv` | 40 rows: 20 recommended Apps + 20 recently added Actions |
| `apps/` | 20 app records, one JSON per slug |
| `actions/` | 20 action records, one JSON per slug |
| `downloads/actions.csv` | Clone index for the 20 Actions |
| `downloads/source/` | 20 Action clones + 4 legacy app clones |
| `downloads/source_index.csv` | Combined source table: 24 dirs (20 Actions + 4 legacy Apps) |
| `downloads/app_sources.csv` | Source status for the 20 current Apps |
| `downloads/index.csv` | Current 20 Apps with explicit clone/no-clone decisions |
| `downloads/SOURCES.md` | What is vendored, what is not, and why |

## App source status — 0 current clones

The Apps are SaaS/OAuth or private-repo integrations. Of the 20:

- **12** list **no repository URL**: `gitguardian`, `google-cloud-build`, `jira-software-github`, `slack-github`,
  `azure-pipelines`, `travis-ci`, `sonarcloud`, `aws-connector-for-github`, `codemagic-ci-cd`, `snyk`,
  `shopify-online-store`, `azure-boards`.
- **6** list a **private** repository: `render`, `lovablebot`, `coderabbitai`, `linear`, `linear-code`,
  `azure-pipelines-oauth`.
- `opencode-copilot` lists `anomalyco/opencode` (public, the OpenCode project/editor, not a MOON-AI app source).
- `circleci` lists `circleci-public` (a GitHub org profile, not an application repository).

So there are **no current app sources to clone**. The Install click in GitHub is the only "download" for those
integrations; Snyk's app was already live before this review, and no standalone app source was cloned.

## Action clones — all 20

Each of the 20 recently added Actions was cloned shallow (`--depth 1`) and pinned to the commit recorded
in `downloads/actions.csv` and `downloads/source_index.csv`. Total is about 1.2 GiB on disk. See that file for the exact
per-action commit, default branch, size and file count.

Legacy note: the earlier 35-app snapshot had four open-source apps (Pull Request Size, Ranger, Octobox,
LaunchDarkly agent) whose source is the app. Those four are still cloned and pinned under `downloads/source/`
but are not in the current 20 App list. See `SOURCES.md` and `source/_pins.json`.

## Before you commit or run anything

- 34 MB of third-party app source (4 legacy apps), all with a LICENSE file — read each license before committing
  into MOON-AI.
- 1.2 GiB on disk of Action source trees — these are tool sources, not installed Actions. They are not enabled in MOON-AI
  and have no repository access granted.
- Nothing here has been installed or granted repository access on MOON-AI.

## Refresh

Re-capture the live Marketplace lists with `python3 refresh_marketplace.py` (it rewrites `marketplace.csv`, `apps/`,
`actions/` and `marketplace_lists.json`). Clone index for current Actions: `python3 clone_actions.py`. Legacy app
pins: `downloads/source/_pins.json`.