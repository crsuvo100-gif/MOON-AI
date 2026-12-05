# downloads — source that could actually be downloaded

The GitHub Marketplace page offers a lot of apps, but only some of them can be *downloaded*: open-source apps with a public
repository. SaaS apps (Jira, Azure Boards, CircleCI, Linear, GitGuardian, Datree, …) have no source to fetch — installing
them means authorizing them in GitHub with a scope set of your choosing.

This folder therefore holds:

- `index.csv` — all **35** apps (20 recommended + 18 recently added, 3 on both), with type, install count, whether a
  source was vendored, and the artifact path or an explicit "none — install click only". Two extra columns record the
  decision for this project: `verdict` (`enable` / `optional` / `skip`) and a one-line `reason` per app.
- `source/<slug>/` — shallow clones of the 4 open-source apps that are real code (see [SOURCES.md](SOURCES.md)).
- `source/_pins.json` — pinned commit, file count, size and license for each vendored repo.
- Per-app listing payloads live one level up in `../apps/<slug>.json` (the full GitHub payload for each app).

## What this folder is not

It is not an installation. Nothing here is enabled on MOON-AI, no repo permission has been granted, and no app has been
added to the project. To use one: open `listing_url` from `index.csv` → **Install** → choose this repository (or all) →
review and approve the permissions shown.

## Refreshing

`../fetch_apps.py` re-crawls the two marketplace lists and rewrites `../apps.csv` and `../apps/*.json`. Re-run it, then
re-check which apps still expose a public repo before re-vendoring anything.
