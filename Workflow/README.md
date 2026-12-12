# Workflow — GitHub Marketplace archive

Current capture of the GitHub Marketplace items named by the **"Recommended"** Apps list and the **"Recently added"**
Actions list at <https://github.com/marketplace>.

- **Apps captured: 20** (Recommended)
- **Actions captured: 20** (Recently added)
- **Total listings: 40** — Recommended 20 + recently added 20; union 40, overlap 0
- Per-item JSON: `apps/<slug>.json` (20) and `actions/<slug>.json` (20)
- Flat index: `apps.csv` (20 current Apps) and `marketplace.csv` (40 listings)
- Action sources cloned: `downloads/source/` (20 Actions, ~1.2 GiB on disk)
- Legacy app sources retained: 4 repos, 34 MB (PR Size, Ranger, Octobox, LaunchDarkly agent)

> These are metadata snapshots, not installs and not vendored app source. To use an App: open its `page_url`, then
> **Install** in GitHub (Settings → Applications → ...) and grant only the permissions you need. To use an Action:
> copy the `uses:` reference from its `page_url` into a workflow and pin the commit from `actions.csv`.

## Files

| Path | What |
|---|---|
| `marketplace.csv` | Authoritative 40-row capture (20 Apps + 20 Actions) |
| `apps.csv` | Current 20 Apps with the flat listing columns |
| `apps/` | 20 App JSON records |
| `actions/` | 20 Action JSON records |
| `marketplace_lists.json` | The two list slugs and their order |
| `refresh_marketplace.py` | Re-captures the two live Marketplace views (stdlib, no auth) |
| `install_manifest.md` | Curated install order for the current 20 Apps (Snyk retired; CodeRabbit and SonarQube need install clicks; 17 skipped) |
| `clone_actions.py` | Resumable, pin-aware shallow-clone runner for the 20 Actions |
| `downloads/actions.csv` | Clone index for the 20 Action sources |
| `downloads/source/` | 20 Action clones + 4 legacy app clones |
| `downloads/source_index.csv` | All 24 source dirs (20 Actions + 4 legacy Apps) |
| `downloads/app_sources.csv` | Source status for the 20 current Apps |
| `downloads/index.csv` | Current 20 Apps with clone decision table (all no-clone) |
| `downloads/SOURCES.md` | What is vendored, what is not, and why |

## Recommended Apps (20)

| # | App | Slug | Type | Categories | Installs | Verified owner |
|---:|---|---|---|---|---:|---|
| 1 | [Render](https://github.com/marketplace/render) | `render` | Integration | Deployment;Continuous integration | 5,495,922 | — |
| 2 | [LovableBot](https://github.com/marketplace/lovablebot) | `lovablebot` | Integration | AI Assisted | 2,637,424 | — |
| 3 | [OpenCode](https://github.com/marketplace/opencode-copilot) | `opencode-copilot` | OauthApplication | AI Assisted | 626,870 | — |
| 4 | [GitGuardian](https://github.com/marketplace/gitguardian) | `gitguardian` | Integration | Security;Monitoring | 592,745 | yes |
| 5 | [Google Cloud Build](https://github.com/marketplace/google-cloud-build) | `google-cloud-build` | Integration | Container CI;Continuous integration | 439,809 | — |
| 6 | [CircleCI](https://github.com/marketplace/circleci) | `circleci` | OauthApplication | Continuous integration;Mobile CI | 426,559 | yes |
| 7 | [Atlassian](https://github.com/marketplace/jira-software-github) | `jira-software-github` | Integration | Project management | 410,289 | yes |
| 8 | [Slack + GitHub](https://github.com/marketplace/slack-github) | `slack-github` | Integration | Chat;Project management | 406,966 | yes |
| 9 | [CodeRabbit](https://github.com/marketplace/coderabbitai) | `coderabbitai` | Integration | AI Assisted;Code review | 393,740 | yes |
| 10 | [Azure Pipelines](https://github.com/marketplace/azure-pipelines) | `azure-pipelines` | Integration | Continuous integration;Deployment | 388,215 | yes |
| 11 | [Travis CI](https://github.com/marketplace/travis-ci) | `travis-ci` | Integration | Continuous integration;Mobile CI | 387,090 | — |
| 12 | [SonarQube Cloud](https://github.com/marketplace/sonarcloud) | `sonarcloud` | Integration | Code quality;Security | 386,828 | yes |
| 13 | [Linear](https://github.com/marketplace/linear) | `linear` | Integration | Project management;AI Assisted | 362,844 | yes |
| 14 | [Linear Code](https://github.com/marketplace/linear-code) | `linear-code` | Integration | Code review;Project management | 306,946 | yes |
| 15 | [AWS Connector for GitHub](https://github.com/marketplace/aws-connector-for-github) | `aws-connector-for-github` | Integration | Continuous integration;Deployment | 297,825 | yes |
| 16 | [Codemagic CI/CD](https://github.com/marketplace/codemagic-ci-cd) | `codemagic-ci-cd` | Integration | Mobile CI;Continuous integration | 267,050 | yes |
| 17 | [Snyk](https://github.com/marketplace/snyk) | `snyk` | OauthApplication | Security;Dependency management | 252,396 | — |
| 18 | [Shopify](https://github.com/marketplace/shopify-online-store) | `shopify-online-store` | Integration | Deployment;Continuous integration | 232,198 | — |
| 19 | [Azure Boards](https://github.com/marketplace/azure-boards) | `azure-boards` | Integration | Project management | 140,205 | yes |
| 20 | [Azure Pipelines (OAuth)](https://github.com/marketplace/azure-pipelines-oauth) | `azure-pipelines-oauth` | OauthApplication | Continuous integration | 134,342 | yes |

## Recently added Actions (20)

| # | Action | Slug | Owner | Stars | Latest release |
| --- | --- | --- | --- | --- | --- |
| 1 | [TruffleHog OSS](https://github.com/marketplace/actions/trufflehog-oss) | `trufflehog-oss` | trufflesecurity | 29,877 | v3.100.1 |
| 2 | [Metrics embed](https://github.com/marketplace/actions/metrics-embed) | `metrics-embed` | lowlighter | 17,507 | v3.34 |
| 3 | [The PR Agent](https://github.com/marketplace/actions/the-pr-agent) | `the-pr-agent` | The-PR-Agent | 16,888 | v0.51.0 |
| 4 | [yq - portable yaml processor](https://github.com/marketplace/actions/yq-portable-yaml-processor) | `yq-portable-yaml-processor` | mikefarah | 16,460 | v4.54.3 |
| 5 | [Prowler Security Scan](https://github.com/marketplace/actions/prowler-security-scan) | `prowler-security-scan` | prowler-cloud | 15,393 | 5.54.0 |
| 6 | [OpenAI Codex Security](https://github.com/marketplace/actions/openai-codex-security) | `openai-codex-security` | openai | 14,583 | npm-v0.12.1 |
| 7 | [Super-Linter](https://github.com/marketplace/actions/super-linter) | `super-linter` | super-linter | 10,690 | v9.0.0 |
| 8 | [Rebuild Armbian and Kernel](https://github.com/marketplace/actions/rebuild-armbian-and-kernel) | `rebuild-armbian-and-kernel` | ophub | 10,408 | Armbian_noble_arm64_server_2026.12 |
| 9 | [Claude Code Action Official](https://github.com/marketplace/actions/claude-code-action-official) | `claude-code-action-official` | anthropics | 10,209 | v1 |
| 10 | [Checkout](https://github.com/marketplace/actions/checkout) | `checkout` | actions | 9,061 | v7.0.1 |
| 11 | [Gosec Security Checker](https://github.com/marketplace/actions/gosec-security-checker) | `gosec-security-checker` | securego | 9,034 | v2.30.0 |
| 12 | [OpenCommit — improve commits with AI 🧙](https://github.com/marketplace/actions/opencommit-improve-commits-with-ai) | `opencommit-improve-commits-with-ai` | di-sukharev | 7,553 | v4.0.0 |
| 13 | [GitHub Readme Streak Stats Action](https://github.com/marketplace/actions/github-readme-streak-stats-action) | `github-readme-streak-stats-action` | DenverCoder1 | 7,217 | v1.8.2 |
| 14 | [jscpd-copy-paste-detector](https://github.com/marketplace/actions/jscpd-copy-paste-detector) | `jscpd-copy-paste-detector` | kucherenko | 6,657 | v5.4.3 |
| 15 | [Avoid AI Writing Gate](https://github.com/marketplace/actions/avoid-ai-writing-gate) | `avoid-ai-writing-gate` | conorbronsdon | 6,539 | v3.41.0 |
| 16 | [SSH Remote Commands](https://github.com/marketplace/actions/ssh-remote-commands) | `ssh-remote-commands` | appleboy | 6,251 | v1.2.5 |
| 17 | [generate-snake-game-from-github-contribution-grid](https://github.com/marketplace/actions/generate-snake-game-from-github-contribution-grid) | `generate-snake-game-from-github-contribution-grid` | Platane | 6,212 | v3.5.0 |
| 18 | [GH Release](https://github.com/marketplace/actions/gh-release) | `gh-release` | softprops | 5,803 | v3.0.5 |
| 19 | [Cache](https://github.com/marketplace/actions/cache) | `cache` | actions | 5,613 | v6.1.0 |
| 20 | [Rebuild Armbian](https://github.com/marketplace/actions/rebuild-armbian) | `rebuild-armbian` | armbian | 5,577 | v26.11.0-trunk.151 |

## Source status

**Current Apps: 0 clones.** All 20 are SaaS/OAuth integrations:

- 12 list no repository URL (`gitguardian`, `google-cloud-build`, `jira-software-github`, `slack-github`,
  `azure-pipelines`, `travis-ci`, `sonarcloud`, `aws-connector-for-github`, `codemagic-ci-cd`, `snyk`,
  `shopify-online-store`, `azure-boards`).
- 6 list a private repository (`render`, `lovablebot`, `coderabbitai`, `linear`, `linear-code`,
  `azure-pipelines-oauth`).
- `opencode-copilot` lists `anomalyco/opencode` (public, but it is the OpenCode project/editor, not a MOON-AI app).
- `circleci` lists `circleci-public` (a GitHub org profile, not an application repository).

**Actions: all 20 cloned.** Each is shallow (`--depth 1`) at the commit pinned in `downloads/actions.csv` and
`downloads/source_index.csv`. The clones are tool sources, not installed Actions; no repository access was granted.

**Legacy: 4 app clones retained.** Pull Request Size, Ranger, Octobox and the LaunchDarkly agent came from the earlier
35-app snapshot; their sources are the app itself and are still pinned in `downloads/source/_pins.json`. They are not
in the current 20 App list.

## Refresh

```bash
python3 Workflow/refresh_marketplace.py   # rewrites marketplace.csv, apps/, actions/, marketplace_lists.json
python3 Workflow/clone_actions.py         # re-clones the 20 Action sources (idempotent)
```

`refresh_marketplace.py` re-reads the two Marketplace views and overwrites the JSON/CSV captures. It does not install
anything. `clone_actions.py` is idempotent and pin-aware: it reads the commit from `downloads/actions.csv` and
restores it after a clone (a fresh clone starts from the default branch); an existing valid checkout is skipped, so
re-runs do not re-download.

## Notes

- Captured from the public Marketplace pages; no tokens, no installs, no account.
- `type` here is GitHub's own: *Integration* (GitHub App) vs *OauthApplication* (OAuth app). OAuth apps still need an
  explicit authorize step.
- Installation counts and stars are GitHub's numbers at capture time (2026-12-05) and will drift.
- Pricing is deliberately not stored: the live Marketplace listing is the authoritative price.