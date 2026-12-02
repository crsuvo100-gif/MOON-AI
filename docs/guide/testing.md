# Testing Guide

## Overview
MOON-AI uses `pytest` for unit/integration tests and a headless Textual UI
test for the terminal application. The test suite is structured as:

- `test_build_check.py` — trivial build-gate checks (assert True / arithmetic)
- `tests/` — full integration, module, and UI tests
- `verify/test_build_check.py` — CI verification gate (kept in sync with root)

## Running the tests
```bash
# Full suite (with optional UI test, requires textual.testing):
python -m pytest tests -q --timeout=120 -p no:cacheprovider

# Build gate only:
python -m pytest test_build_check.py -q

# Verify CI gate:
cd verify && make verify
```

## Test categories
- `tests/test_build_check.py` — module import + build artifact checks
- `tests/test_ui_launch.py` — **optional** headless Textual UI launch test;
  requires `textual.testing` (not shipped in textual 6.2.1). Skips gracefully
  when the dependency is absent (`pytest.importorskip`).
- `tests/test_driver.py`, `tests/test_pilot.py`, `tests/test_app.py` — driver,
  pilot, and app-level integration (run with `--cov` for coverage)

## Adding a new test
1. Place under `tests/` with a `test_*.py` name.
2. Mark UI tests with the `live` marker (registered in `conftest.py`).
3. Optional UI tests must use `pytest.importorskip("textual.testing", ...)`
   so CI can run without the optional dependency.
4. Re-run `pytest` and update `TEST_REPORT.md`.

## Coverage
```bash
python -m pytest --cov=src --cov-report=term-missing
```
