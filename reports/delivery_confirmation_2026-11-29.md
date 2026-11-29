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

## Fresh-machine installability (GitHub → any OS)

- Added `scripts/setup_repo.py`, a single portable bootstrap for Linux, macOS and Windows:
  - accepts `--yes`, `--repo-url`, `--ssh`, `--target`, `--no-clone`, `--python`, `--venv-name`, `--no-venv`, `--extras`, `--skip-doctor`, `--dry-run`;
  - uses Python 3.10+ only and reuses the current checkout or clones the canonical repo;
  - creates `.venv` unless disabled, installs the package with optional extras, seeds `.env` from `.env.example` only when `.env` is absent, and runs `moon doctor` non-fatally.
- Rewrote `docs/INSTALLATION.md` with correct `MOON-AI.git` URLs, removed stale `setup_wizard.py` references, and added cross-platform commands.
- Updated `README.md` quick-start, install, and recovery sections to use the bootstrap and avoid the old `cd MOON` / `setup_wizard.py` instructions.
- Reworked `scripts/install.sh` to derive paths from its own location, use the active interpreter consistently, avoid hardcoded Python site-packages paths, never overwrite `.env`, and drop the removed wizard call.
- Added `tests/test_setup_repo.py` covering portable options and a dry run; `pytest tests/test_setup_repo.py` → 2 passed.
- Removed stale `.gitmodules` (two entries had no gitlink) and corrected the digital-twin doc that referenced it.
- Dry-run proof from the checkout: `python3 scripts/setup_repo.py --yes --no-clone --skip-doctor --dry-run --extras hf,data` completed with exit 0 and printed the exact pip commands without changing files.
- Post-change `make verify-full` → exit 0 with `SUMMARY: 21/21 checks passed`; `python3 -m py_compile`, `bash -n`, and focused pytest on the new bootstrap test all passed.
- Fresh GitHub proof: cloned `git@github.com:crsuvo100-gif/MOON-AI.git` at `18e8a8e` into a clean scratch directory, ran `python3 scripts/setup_repo.py --yes --no-clone --venv-name .venv --extras ''`, and got exit 0. It created `.venv`, installed `moon-ai-agent 0.1.0` editable from the clone, seeded `.env` from the example, and `moon doctor` reported `WARN (2 warnings, 0 failed)` (only first-run DB files absent). `.venv/bin/moon version` printed `moon-ai-agent 0.1.0` and the clone stayed clean (`git status --short --branch` = `## main...origin/main`).
- Branch checks for `18e8a8e`: `typecheck` and `build` both `success/completed`.

## First-run database warnings — resolved

- Root cause: `main._cmd_doctor` only did `Path.is_file()` checks; it never created
  `data/agents/agent_factory.db` or `data/executions.db`. Those SQLite files are
  generated state created lazily by `AgentStore._ensure_schema()` and
  `ExecutionManager._init_db()`, so a fresh clone legitimately had neither file.
- Fix: `main._cmd_doctor` now constructs `AgentStore(Path("data/agents/agent_factory.db"))`
  and `ExecutionManager(Path("data/executions.db"))` before reporting, so the doctor
  leaves the installation in the state it reports as healthy. Runtime DB files remain
  gitignored and are never committed.
- Added `tests/test_doctor_databases.py`: in a clean temporary checkout the doctor
  creates both databases, reports `[PASS] ... exists`, no longer prints
  `not created yet`, and returns 0. Focused pytest → 3 passed (including the two
  setup-bootstrap tests).
- Added a reproducible whole-program map: `scripts/generate_program_inventory.py`
  writes `reports/moon_ai_function_inventory.json` (500 modules, 932 classes,
  4,800 functions/methods) and `docs/PROGRAM_REFERENCE.md`; linked from README and
  `scripts/README.md`. Regenerate with `python3 scripts/generate_program_inventory.py`.
- `make verify-full` after the fix → exit 0, `SUMMARY: 21/21 checks passed`.
- Fresh GitHub proof at `75e683c`: cloned `git@github.com:crsuvo100-gif/MOON-AI.git`,
  confirmed both DB files were absent before setup, then ran
  `python3 scripts/setup_repo.py --yes --no-clone --venv-name .venv --extras ''`.
  Setup exited 0, both DB files existed afterwards, `moon doctor` printed
  `[PASS] db:... exists` twice and `RESULT: PASS`, `.venv/bin/moon version` printed
  `moon-ai-agent 0.1.0`, and the clone stayed clean (`## main...origin/main`).
- Branch checks for `75e683c`: `typecheck` and `build` both `success/completed`.
