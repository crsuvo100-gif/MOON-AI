# MOON-AI Delivery Confirmation — 2026-11-29

## Merge

- Pull request: #3 (`build/full-moon-ai` → `main`)
- State: MERGED
- Merge commit: `6788d274743d3329a23c7ec0249311d498b49c09`
- Main branch: `origin/main` at the merge commit above; local `main` fast-forwarded.

## Post-merge CI (merge commit)

| Workflow | Run | Result |
| --- | --- | --- |
| MOON CI | 46294786460 | success |
| Pyrefly Type Check | 46294786476 | success |
| Graph Update: pip | 46294793647 | success |

## Local verification on `main`

- `ruff check app scripts tests main.py cli.py moon_terminal.py moon/` → `All checks passed!`
- `python -m mypy app` → `Success: no issues found in 358 source files`
- `python -m pytest tests -o addopts='' -q --tb=no` → `1049 passed, 2 skipped in 166.18s`
- `python -m pyrefly check` → `0 errors (82 warnings, 67 suppressed)`

## Notes

- Vercel's external preview check on the pull request head reported failure; it is
  not a required branch check and is not part of the Python/CI verification set.
- No credentials or ignored runtime state were added to the repository.

## Final failing-test audit and build verification

- `python -m pytest -o addopts='' -q --tb=short` → **1049 passed, 2 skipped** in 173.79s.
- `make test` → exit 0, no failures.
- `make build` → exit 0, package and console-script artifacts rebuilt.
- `make verify-full` → full byte-compilation, full pytest suite, and 21/21 live smoke checks passed.
- `ruff check`, `mypy app`, and `pyrefly check` → no errors (pyrefly only pre-existing non-blocking warnings).
- No failing test was found; no new code fix was needed. The previously committed dependency and import fixes already cover the CI/Python-version gaps that could surface as test failures.
