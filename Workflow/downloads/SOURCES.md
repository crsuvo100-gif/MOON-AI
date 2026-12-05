# Vendored source — 4 of 35 apps

Only these four apps on the listing are open source with a public repo that **is** the app, so their source could actually be
cloned into this folder. The other 31 are SaaS/OAuth apps: the marketplace listing has no source, so there is nothing to
download — only an **Install** click in GitHub plus a permission grant.

| App | Repo | Commit | Size | Files | License | What it is |
|---|---|---|---|---:|---|---|
| Pull Request Size | `noqcks/pull-request-size` | `c0c77afca5` | 2 MB | 74 | LICENSE | GitHub App that reports PR size/complexity metrics |
| Ranger | `reporanger/ranger` | `3a8de41c03` | 8 MB | 97 | LICENSE | GitHub App for automated PR review rules |
| Octobox | `octobox/octobox` | `404c31c89a` | 24 MB | 2001 | LICENSE.txt | Self-hostable "second inbox" for GitHub PRs/issues |
| LaunchDarkly agent | `launchdarkly/launchdarkly-github-agent` | `6bee872217` | 2 MB | 89 | LICENSE.md | LaunchDarkly flag-management agent for GitHub |

Details per repo (exact commit, file count, size, license filename, clone time) are in
[`source/_pins.json`](source/_pins.json). Every clone is shallow (`--depth 1`) at a fixed commit, so it does not drift.
Refresh one with:

```sh
git -C downloads/source/<slug> fetch --depth 1 origin && git -C downloads/source/<slug> checkout FETCH_HEAD
```

## Before you commit or run anything

- 34 MB of third-party code, all with a LICENSE file — read each license before committing into MOON-AI.
- These are **source archives, not installed apps**. Octobox and Ranger need a database, a server and their own GitHub App
  credentials; Pull Request Size and the LaunchDarkly agent are meant to be deployed as a GitHub App/Action.
- Nothing here has been installed on MOON-AI or granted any repository access.

See [index.csv](index.csv) for the full 35-app table.
