# Workflow — GitHub Marketplace app archive

Downloads for the **MOON-AI** project: every app listed on <https://github.com/marketplace> that is marked **recommended** (top of the Apps grid) or **recently added**, captured with full listing metadata.

- Apps archived: **35**  (20 recommended + 18 recently added, 3 on both lists)
- Per-app JSON: `apps/<slug>.json` (full payload GitHub serves, incl. description, categories, owner, verification, links)
- Flat index: `apps.csv`
- Refresher: `fetch_apps.py` (stdlib only, no auth, no installs)
- Vendored source for the open-source apps: `downloads/` (4 repos cloned at pinned commits, 36 MB)
- `downloads/index.csv` — the same 35 apps with an explicit "vendored / not vendored" and artifact path per row

> These are metadata snapshots, not vendored code and not installs. To use an app: open its `listing_url`, then **Install** in GitHub (Settings → Applications → ... ) and grant only the permissions you need.

## Index

| # | App | Marketplace | Type | Categories | Installs | Verified owner | Listed as |
|---:|---|---|---|---|---:|---|---|
| 1 | [Atlassian](https://github.com/marketplace/jira-software-github) | `jira-software-github` | Integration | Project management | 410,192 | yes | Recommended + Recently added |
| 2 | [AWS Connector for GitHub](https://github.com/marketplace/aws-connector-for-github) | `aws-connector-for-github` | Integration | Continuous integration;Deployment | 297,737 | yes | Recommended |
| 3 | [Azure Boards](https://github.com/marketplace/azure-boards) | `azure-boards` | Integration | Project management | 140,198 | yes | Recommended + Recently added |
| 4 | [Azure Pipelines](https://github.com/marketplace/azure-pipelines) | `azure-pipelines` | Integration | Continuous integration;Deployment | 388,189 | yes | Recommended |
| 5 | [Azure Pipelines (OAuth)](https://github.com/marketplace/azure-pipelines-oauth) | `azure-pipelines-oauth` | OauthApplication | Continuous integration | 134,264 | yes | Recommended |
| 6 | [boss-bounty](https://github.com/marketplace/boss-bounty) | `boss-bounty` | Integration | Utilities;Open Source management | 1,033 | — | Recently added |
| 7 | [CircleCI](https://github.com/marketplace/circleci) | `circleci` | OauthApplication | Continuous integration;Mobile CI | 426,460 | yes | Recommended |
| 8 | [CodeFactor](https://github.com/marketplace/codefactor) | `codefactor` | Integration | Code quality;Code review | 8,939 | yes | Recently added |
| 9 | [Codemagic CI/CD](https://github.com/marketplace/codemagic-ci-cd) | `codemagic-ci-cd` | Integration | Mobile CI;Continuous integration | 266,236 | yes | Recommended |
| 10 | [CodeRabbit](https://github.com/marketplace/coderabbitai) | `coderabbitai` | Integration | AI Assisted;Code review | 392,601 | yes | Recommended |
| 11 | [CodeScene](https://github.com/marketplace/codescene) | `codescene` | OauthApplication | Code quality;Code review | 14,688 | yes | Recently added |
| 12 | [Datree](https://github.com/marketplace/datree) | `datree` | Integration | Code review;Code quality | 1,949 | yes | Recently added |
| 13 | [DeepScan](https://github.com/marketplace/deepscan) | `deepscan` | OauthApplication | Code quality;Code review | 3,730 | yes | Recently added |
| 14 | [Depfu](https://github.com/marketplace/depfu) | `depfu` | Integration | Dependency management | 2,640 | — | Recently added |
| 15 | [GitGuardian](https://github.com/marketplace/gitguardian) | `gitguardian` | Integration | Security;Monitoring | 592,688 | yes | Recommended |
| 16 | [Google Cloud Build](https://github.com/marketplace/google-cloud-build) | `google-cloud-build` | Integration | Container CI;Continuous integration | 439,517 | — | Recommended |
| 17 | [HTML/CSS to Image](https://github.com/marketplace/html-css-to-image) | `html-css-to-image` | OauthApplication | Utilities;Publishing | 2,420 | — | Recently added |
| 18 | [Imgbot](https://github.com/marketplace/imgbot) | `imgbot` | Integration | Code quality | 53,551 | yes | Recently added |
| 19 | [LaunchDarkly agent](https://github.com/marketplace/launchdarkly-agent) | `launchdarkly-agent` | Integration | Agent apps | 84 | — | Recently added |
| 20 | [Linear](https://github.com/marketplace/linear) | `linear` | Integration | Project management;AI Assisted | 362,892 | yes | Recommended |
| 21 | [Linear Code](https://github.com/marketplace/linear-code) | `linear-code` | Integration | Code review;Project management | 306,037 | yes | Recommended |
| 22 | [LovableBot](https://github.com/marketplace/lovablebot) | `lovablebot` | Integration | AI Assisted | 2,635,094 | — | Recommended |
| 23 | [Octobox](https://github.com/marketplace/octobox) | `octobox` | Integration | Project management;Open Source management | 6,068 | yes | Recently added |
| 24 | [OpenCode](https://github.com/marketplace/opencode-copilot) | `opencode-copilot` | OauthApplication | AI Assisted | 625,469 | — | Recommended |
| 25 | [Pull Request Size](https://github.com/marketplace/pull-request-size) | `pull-request-size` | Integration | Code quality | 1,562 | yes | Recently added |
| 26 | [Ranger](https://github.com/marketplace/ranger) | `ranger` | Integration | Utilities;Open Source management | 854 | yes | Recently added |
| 27 | [Render](https://github.com/marketplace/render) | `render` | Integration | Deployment;Continuous integration | 5,485,543 | — | Recommended |
| 28 | [Shopify](https://github.com/marketplace/shopify-online-store) | `shopify-online-store` | Integration | Deployment;Continuous integration | 232,048 | — | Recommended |
| 29 | [Slack + GitHub](https://github.com/marketplace/slack-github) | `slack-github` | Integration | Chat;Project management | 406,794 | yes | Recommended + Recently added |
| 30 | [Snyk](https://github.com/marketplace/snyk) | `snyk` | OauthApplication | Security;Dependency management | 252,327 | — | Recommended |
| 31 | [SonarQube Cloud](https://github.com/marketplace/sonarcloud) | `sonarcloud` | Integration | Code quality;Security | 386,606 | yes | Recommended |
| 32 | [todo](https://github.com/marketplace/todo) | `todo` | Integration | Project management | 4,042 | — | Recently added |
| 33 | [Travis CI](https://github.com/marketplace/travis-ci) | `travis-ci` | Integration | Continuous integration;Mobile CI | 387,093 | — | Recommended |
| 34 | [utterances](https://github.com/marketplace/utterances) | `utterances` | Integration | Publishing | 27,212 | — | Recently added |
| 35 | [vuegg](https://github.com/marketplace/vuegg) | `vuegg` | OauthApplication | Utilities | 1 | — | Recently added |

## By category

- **AI Assisted** (4): CodeRabbit, Linear, LovableBot, OpenCode
- **Agent apps** (1): LaunchDarkly agent
- **Chat** (1): Slack + GitHub
- **Code quality** (7): CodeFactor, CodeScene, Datree, DeepScan, Imgbot, Pull Request Size, SonarQube Cloud
- **Code review** (6): CodeFactor, CodeRabbit, CodeScene, Datree, DeepScan, Linear Code
- **Container CI** (1): Google Cloud Build
- **Continuous integration** (9): AWS Connector for GitHub, Azure Pipelines, Azure Pipelines (OAuth), CircleCI, Codemagic CI/CD, Google Cloud Build, Render, Shopify, Travis CI
- **Dependency management** (2): Depfu, Snyk
- **Deployment** (4): AWS Connector for GitHub, Azure Pipelines, Render, Shopify
- **Mobile CI** (3): CircleCI, Codemagic CI/CD, Travis CI
- **Monitoring** (1): GitGuardian
- **Open Source management** (3): boss-bounty, Octobox, Ranger
- **Project management** (7): Atlassian, Azure Boards, Linear, Linear Code, Octobox, Slack + GitHub, todo
- **Publishing** (2): HTML/CSS to Image, utterances
- **Security** (3): GitGuardian, Snyk, SonarQube Cloud
- **Utilities** (4): boss-bounty, HTML/CSS to Image, Ranger, vuegg

## CI/CD & code-quality focus

20 of 35 apps are CI/CD, code review, code quality or dependency tooling — the useful set for a build pipeline.

| App | Categories | Installs |
|---|---|---:|
| [Render](https://github.com/marketplace/render) | Deployment;Continuous integration | 5,485,543 |
| [Google Cloud Build](https://github.com/marketplace/google-cloud-build) | Container CI;Continuous integration | 439,517 |
| [CircleCI](https://github.com/marketplace/circleci) | Continuous integration;Mobile CI | 426,460 |
| [CodeRabbit](https://github.com/marketplace/coderabbitai) | AI Assisted;Code review | 392,601 |
| [Azure Pipelines](https://github.com/marketplace/azure-pipelines) | Continuous integration;Deployment | 388,189 |
| [Travis CI](https://github.com/marketplace/travis-ci) | Continuous integration;Mobile CI | 387,093 |
| [SonarQube Cloud](https://github.com/marketplace/sonarcloud) | Code quality;Security | 386,606 |
| [Linear Code](https://github.com/marketplace/linear-code) | Code review;Project management | 306,037 |
| [AWS Connector for GitHub](https://github.com/marketplace/aws-connector-for-github) | Continuous integration;Deployment | 297,737 |
| [Codemagic CI/CD](https://github.com/marketplace/codemagic-ci-cd) | Mobile CI;Continuous integration | 266,236 |
| [Snyk](https://github.com/marketplace/snyk) | Security;Dependency management | 252,327 |
| [Shopify](https://github.com/marketplace/shopify-online-store) | Deployment;Continuous integration | 232,048 |
| [Azure Pipelines (OAuth)](https://github.com/marketplace/azure-pipelines-oauth) | Continuous integration | 134,264 |
| [Imgbot](https://github.com/marketplace/imgbot) | Code quality | 53,551 |
| [CodeScene](https://github.com/marketplace/codescene) | Code quality;Code review | 14,688 |
| [CodeFactor](https://github.com/marketplace/codefactor) | Code quality;Code review | 8,939 |
| [DeepScan](https://github.com/marketplace/deepscan) | Code quality;Code review | 3,730 |
| [Depfu](https://github.com/marketplace/depfu) | Dependency management | 2,640 |
| [Datree](https://github.com/marketplace/datree) | Code review;Code quality | 1,949 |
| [Pull Request Size](https://github.com/marketplace/pull-request-size) | Code quality | 1,562 |

## Not workflow tooling (listed by the marketplace, skipped for CI)

- boss-bounty — Utilities;Open Source management
- HTML/CSS to Image — Utilities;Publishing
- LaunchDarkly agent — Agent apps
- Ranger — Utilities;Open Source management
- todo — Project management
- utterances — Publishing
- vuegg — Utilities

## Refresh

```bash
python3 Workflow/fetch_apps.py --source both   # ~35 page loads, ~1 min
```
The script re-reads the two Marketplace views, overwrites `apps/*.json`, and rewrites `apps.csv`. It keeps the `sources` label when an app appears on both lists.

## Notes

- Captured from the public Marketplace pages; no tokens, no installs, no account.
- `types` here are GitHub's own: *Integration* (GitHub App) vs *OauthApplication* (OAuth app). OAuth apps still need an explicit authorize step.
- Installation counts are GitHub's current numbers at capture time and will drift.
- Pricing is deliberately not stored: `pricing_url` per app is the authoritative, live price list.
