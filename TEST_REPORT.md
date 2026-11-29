# MOON-AI — Verification / Test Report

**Date:** 2026-11-28 · **Root:** `/home/meow/Projects/MOON-AI`
All commands below were executed locally; no remote or destructive git operation was performed.

## Commands and results

| Check | Command | Result |
| --- | --- | --- |
| Compile | `.venv/bin/python -m compileall -q app moon main.py cli.py` | exit 0 |
| Full suite | `.venv/bin/python -m pytest tests -o addopts='' -q --tb=no` | **1050 passed, 1 skipped, 1 warning in 171.81s** (exit 0) |
| Auth aliases | `.venv/bin/python -m pytest tests/unit/test_terminal_token_config.py tests/unit/test_gateway_auth_binding.py -o addopts='' -q` | 7 new + 17 related tests pass |
| OpenAPI IDs | `.venv/bin/python -m pytest tests/unit/test_openapi_operation_ids.py -o addopts='' -q` | pass (94 unique / 94 operations) |
| Doctor | `.venv/bin/python -m moon doctor` | exit 0; **16 PASS / 0 WARN / 0 FAIL**, RESULT: PASS |
| Docker config | `python -c "import yaml; yaml.safe_load(open('docker-compose.yml'))"` | parses; CMD is `uvicorn app.terminal_interface:app --host 0.0.0.0 --port 8777` |

## Warning (non-blocking)

`pandas` reports `bottleneck 1.4.2` older than its recommended `1.5.0`.
This is an optional accelerator warning only; all tests pass.

## Evidence files

- `reports/run_report_2026-11-28.md` — doctor run artifact (pre/post-fix history in git-untracked form).
- Regression tests added: `tests/unit/test_terminal_token_config.py`, `tests/unit/test_openapi_operation_ids.py`.

## What was NOT verified

- Container startup with a live Docker daemon (docker CLI not available in this environment).
  Dockerfile/compose were validated by inspection and YAML parsing only.
- Live HUD, Telegram, ACP, cloud providers, clean-wheel install, systemd units.
