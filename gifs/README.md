# GIFs

Local stock of reaction / UI GIFs downloaded from Tenor (see Google's
[media documentation](https://developers.google.com/tenor/guides/quickstart)).

## Contents

| Path | Purpose |
|---|---|
| `download.py` | Downloads a query list into this folder and appends rows to `manifest.csv` |
| `queries.txt` | Queries to fetch (one per line; `#` = comment) |
| `manifest.csv` | One row per file: source, title, author, license, size, sha256 |
| `*.gif` | Stock media |

Nothing in this folder is wired into the build, tests, or any runtime path.
The directory is inert until a task explicitly consumes it.

## Layout

```
gifs/
├── download.py
├── manifest.csv
├── queries.txt
└── <slug>-<index>.gif
```

## Fetching

Needs `TENOR_API_KEY` (free from the
[Tenor quickstart](https://developers.google.com/tenor/guides/quickstart)).
Put it in `~/.hermes/.env` or export it; the script reads the env var only.

```bash
cd /home/meow/Projects/MOON-AI
TENOR_API_KEY=... python gifs/download.py            # every query in queries.txt
TENOR_API_KEY=... python gifs/download.py -n 3 thumbs up   # ad-hoc, max 3 results
```

Flags: `--limit N` (results per query, default 5), `--max-bytes N` (skip
files larger than N, default 20 MB), `--dry-run` (print plan only).

## Provenance

Tenor returns media plus `created_by`, `title` and the clip URL. Every file is
recorded in `manifest.csv` with its Tenor URL, so anything in this folder can
be traced or replaced. Tenor-hosted GIFs carry their own licensing — check the
clip page before redistributing the folder publicly.

## Adding files later

Preferred: run `download.py` so the manifest stays complete. Drop in a file by
hand only if you also append its manifest row by hand (or the provenance is
lost).
