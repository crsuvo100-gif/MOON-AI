# Clean-venv reproducibility (R-03)

Proof that a brand-new environment, installed only from `requirements.txt`,
builds and passes the same suite as the development venv.

## Method

1. `python3 -m venv` in an empty directory (no repo artifacts, no caches reused).
2. `pip install -r requirements.txt`
3. `pip install -e . --no-deps` (editable, no dependency resolution)
4. `pytest tests -q` (fast tier)
5. `pytest tests -q -m "slow or e2e"` (opt-in tier)
6. `python scripts/live_smoke_pipeline.py` (21 structural/runtime checks)

## Gap found and fixed

The first clean run installed 62 packages against 91 in the dev venv. The
diff was not tooling noise: **`flask` and `flask-socketio` were missing from
`requirements.txt`**, even though `pyproject.toml` declares them and
`app/terminal_interface.py` imports them directly. A user following
`pip install -r requirements.txt` would have gotten an importable package that
could not start the web/API server (`make serve-web`).

`requirements.txt` now lists both under the Web framework / API section.

## Results (after the fix)

| Step | Result |
| --- | --- |
| Empty venv + `pip install -r requirements.txt` | OK |
| `pip install -e . --no-deps` | OK |
| Import check (`flask`, `flask_socketio`, `fastapi`, `mcp`, `openpyxl`, `qrcode`) | OK |
| Fast test tier | pass (1 skipped) |
| Slow / e2e tier | pass |
| Live smoke pipeline | 21/21 checks passed |

## Notes

- The remaining dev-vs-clean difference is developer tooling (ruff, mypy,
  black, pylint and their deps) plus the editable install itself, all of which
  are intentionally not runtime requirements.
- `requirements.lock` (RC-03) already pins the resolved set; this proof now
  covers the "install from the human-readable file" path too.
- Not covered here: the live-data migration in R-02, which still needs its own
  approval and a restore drill on a copy.