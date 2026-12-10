# Source status — current 20 Apps, 20 Actions, 4 legacy app sources

## Current 20 recommended Apps: 0 vendored

GitHub Marketplace **Apps** are OAuth/SaaS integrations. Eight of the 20 list a repository URL — six private, plus `opencode-copilot`
and `circleci`. The two public entries are not standalone app sources; the six private entries are app sources that are not public:

- `opencode-copilot` → `https://github.com/anomalyco/opencode` (public, ~803 MB per the listing). It is the OpenCode
  project/editor, not a MOON-AI app source. Not cloned.
- `circleci` → `https://github.com/circleci-public` (a GitHub org profile, not an application repository).

The other 18 have no public app source:

- 12 list **no repository URL**: `gitguardian`, `google-cloud-build`, `jira-software-github`, `slack-github`,
  `azure-pipelines`, `travis-ci`, `sonarcloud`, `aws-connector-for-github`, `codemagic-ci-cd`, `snyk`,
  `shopify-online-store`, `azure-boards`.
- 6 list a **private** repository: `render`, `lovablebot`, `coderabbitai`, `linear`, `linear-code`,
  `azure-pipelines-oauth`.

Per-app detail is in [`app_sources.csv`](app_sources.csv) and [`index.csv`](index.csv).

## Current 20 recently added Actions: all 20 vendored

Every one of the 20 recently added Actions has a public source repository and is shallow-cloned under
`source/<slug>/` at the commit recorded in `actions.csv` / `source_index.csv` (a fresh clone may start from the
default branch; the recorded commit is restored). Total size is about **1.2 GiB on disk**.
See [`actions.csv`](actions.csv) for the clone index and [`source_index.csv`](source_index.csv) for the combined
source table. Pin any clone with:

```sh
git -C downloads/source/<slug> checkout <commit>
```

(`<commit>` is recorded in `actions.csv` / `source_index.csv`.)

## 4 legacy app sources retained (not part of the current 20)

The earlier 35-app snapshot had four open-source apps whose source **was** the app. Those four sources are still
cloned and pinned, but they are no longer in the current 20 recommended Apps. They are retained for reference:

| App | Repo | Commit | Files | Size | License |
|---|---|---|---|---:|---|
| Pull Request Size | `noqcks/pull-request-size` | `c0c77afca50e7d5ba7d2787f3ca646b4d21f6cde` | 45 | 1.5M | LICENSE |
| Ranger | `reporanger/ranger` | `3a8de41c03b2b0620b4ec4122e821a57993a3caa` | 68 | 7.6M | LICENSE |
| Octobox | `octobox/octobox` | `404c31c89a77301efc1d3aa04ec44be7b94c55d7` | 1972 | 24M | LICENSE.txt |
| LaunchDarkly agent | `launchdarkly/launchdarkly-github-agent` | `6bee872217759348fa5da96484f86d0d0208486a` | 60 | 1.2M | LICENSE.md |

Details (exact commit, file count, size, license, clone time) are in [`source/_pins.json`](source/_pins.json).
All four are shallow clones at fixed commits and do not drift. Refresh one with:

```sh
git -C downloads/source/<slug> fetch --depth 1 origin && git -C downloads/source/<slug> checkout FETCH_HEAD
```

## Before you commit or run anything

- **4 legacy app sources, 34 MB total**, all with a LICENSE file — read each license before committing into MOON-AI.
- **20 action clones, ~1.2 GiB on disk total** — these are tool source trees, not installed Actions. They are not enabled in
  MOON-AI and have no repository access granted.
- These are **source archives, not installed apps**. The four legacy apps that need a database/server (Octobox, Ranger)
  also need their own GitHub App credentials. Nothing here has been installed on MOON-AI.

See [`source_index.csv`](source_index.csv) for all 24 source directories (20 actions + 4 legacy apps), and
`../apps.csv` / `marketplace.csv` for the current 40-listing capture.