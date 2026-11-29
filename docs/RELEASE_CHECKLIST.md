# MOON-AI Release Checklist

Use this checklist before calling any MOON-AI commit a release. The commands
assume a clean checkout on `main` after `scripts/setup_repo.py` has run.

## 1. Local baseline

```bash
git status --short --branch
python3 -m py_compile scripts/verify_release.py
python3 scripts/verify_release.py --no-fetch
```

Expected:

- branch tracks `origin/main`
- no modified or untracked tracked files
- `RESULT: PASS`

## 2. Automated checks

```bash
make verify-full
```

Expected: compile, import checks, unit tests, and build all pass.

## 3. Fresh-machine proof

```bash
OUT=$(mktemp -d)
git clone https://github.com/crsuvo100-gif/MOON-AI.git "$OUT/moon"
cd "$OUT/moon"
python3 scripts/setup_repo.py --yes --venv-name .venv --extras ""
source .venv/bin/activate
moon version
moon doctor
python3 scripts/verify_release.py
```

Expected:

- `moon-ai-agent 0.1.0`
- `moon doctor` prints `RESULT: PASS`
- `verify_release.py` prints `RESULT: PASS`
- `git status --short --branch` shows a clean `main...origin/main`

## 4. GitHub state

```bash
python3 scripts/verify_release.py
```

Expected checks:

| Check | Expected |
| --- | --- |
| `git fetch` | origin refs updated |
| working tree | clean |
| remote sync | `HEAD == origin/main == ls-remote` |
| tree identity | local tree equals GitHub tree |
| GitHub status | `combined status=success` |
| `moon doctor` | `RESULT: PASS` |

## 5. Deployment status

Confirm the latest deployment status on the commit is `success`:

```bash
gh api 'repos/crsuvo100-gif/MOON-AI/commits/HEAD/statuses?per_page=100' \
  --jq 'sort_by(.created_at)[] | [.created_at,.context,.state] | @tsv'
```

An older `pending` Vercel status is harmless if a later `success` status exists
and the combined commit status is `success`.

## 6. Release record

Record the final values:

```text
TARGET_REPO=crsuvo100-gif/MOON-AI
TARGET_BRANCH=main
TARGET_COMMIT=b124431d2613a95c37041d33b63710aeb77b37a4
TARGET_TREE=7e8b9fee5ac95619cadfedf76ff689f0c055b4cd
RELEASE_TAG=v0.1.2
RELEASE_URL=https://github.com/crsuvo100-gif/MOON-AI/releases/tag/v0.1.2
```

The values above record the `v0.1.2` release. After a later documentation-only
commit, re-run `verify_release.py` and update this block only when cutting a new
release tag.

A release is complete only when every check above passes and the values are
recorded in the release notes.
