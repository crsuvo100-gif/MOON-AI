# MOON — Development Guide

## Prerequisites

- Python 3.10+
- Git
- Ollama (for local LLM)
- Chromium/Chrome (for HUD, optional)

## Setup for Development

```bash
git clone https://github.com/crsuvo100-gif/MOON.git
cd MOON
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-optional.txt
pip install -e .
pip install pytest pytest-asyncio          # for running tests
python setup_wizard.py --yes               # create .env with defaults
```

## Toolchain

One Python environment, one linter, no stray caches:

- Use the repo venv (`.venv`) for everything: `source .venv/bin/activate`, then
  `python -m pytest`, `python -m ruff`, `python -m mypy`. Do not install
  tools into the system interpreter — that is how you get two pytest/ruff
  versions and "works on my machine" results.
- Lint and format check: `python -m ruff check <paths>`. Format: `python -m ruff format --check <paths>`.
- Type check (optional, not a gate): `python -m mypy <changed files>`.
- Cache hygiene: pytest writes `.pytest_cache/`, ruff `.ruff_cache/`,
  coverage `.coverage`/htmlcov. They are gitignored; if a test run behaves
  oddly (stale collection, weird ordering), `python -m pytest -p no:cacheprovider`
  or delete `.pytest_cache/` first.
- `pip install -r requirements.lock` recreates the exact environment from the
  lockfile; `requirements.txt` is the loose source of truth.
- `pytest-cov` is a dev convenience, not a runtime dependency — install it in
  the dev venv, don't add it to the runtime requirements.

## Running Tests

```bash
# Fast tier (unit + integration, the default)
python -m pytest tests -q
# Whole suite in one run (slow + e2e included)
make test

# Specific test file
python -m pytest tests/test_imports.py -v

# With coverage (if installed)
python -m pytest tests --cov=app --cov-report=term-missing
```

### Test Tiers

Every collected test is tagged with one tier marker at collection time, so runs
can be narrowed without moving files or stamping individual tests. The mapping
lives in `tests/conftest.py` (`_E2E_FILES` / `_SLOW_FILES`) and was derived from
a measured `--durations=12` profile, not from file names.

| Tier | Marker | Contents |
| --- | --- | --- |
| default (fast) | `unit`, `integration` | pure logic plus real store/HTTP/process boundaries, no live model |
| slow | `slow` | measured >5s: multi-agent isolation, DB doctor, global connector, computer-use, v1.3 extensions |
| e2e | `e2e` | end-to-end flows, usually with a live model: acceptance flow, e2e verification, live LLM, self-evolution |

```bash
python -m pytest tests -q                  # fast tier: the default (unit + integration)
python -m pytest tests -m slow -q          # slow tier only
python -m pytest tests -m e2e -q           # e2e tier only
python -m pytest tests -m "" -q            # every test in one run
```

The fast tier is **1162 passed / 1 skipped / 0 failed** in the dev venv (the
skip is the headless Textual UI test); the slow+e2e tier is **100 passed /
1 skipped / 0 failed** (101 collected). `python -m pytest tests -q` is the
default; `-m "slow or e2e"` runs the rest. Earlier counts (1097 collected /
1095 passed) predate the auth and error-envelope work and are superseded —
re-run before quoting them. Clean-venv counts were measured before those
changes and need a re-run before being quoted. Live-model tests also
auto-skip when Ollama is unreachable.

### Test Categories

| Directory | Focus |
|-----------|-------|
| `tests/unit/` | Individual component unit tests |
| `tests/integration/` | Component communication tests |
| `tests/agent/` | Agent planning, execution, memory, recovery |
| `tests/runtime/` | Runtime subsystem tests |
| `tests/security/` | Security boundary tests |
| `tests/test_*.py` | Feature-specific tests (each is tagged a tier — see Test Tiers) |

Collected total: **1162** in the dev venv (1162 passed, 1 skipped);
**101** in the slow+e2e tier (100 passed, 1 skipped). Clean-venv totals were
measured before the auth and error-envelope work and need a re-run before
being quoted.

---

## API Error Contract

Every `/api/*` endpoint returns one JSON envelope for failures:

```json
{"error": "Unauthorized", "status": 401}
```

- `401` — missing or invalid bearer token (routes that check the token
  themselves; anything else that fails an HTTP check goes through the same
  handler).
- `404` / `405` — unknown route or method, with the same envelope.
- `422` — request body/params failed validation; `error` is the first
  location that failed (e.g. `body.run.<field>`), not a list.
- Success responses are unchanged; only failure bodies changed, so clients
  should read `error`/`status` instead of `detail`.

Auth is one source of truth: `app/terminal_interface.py::TERMINAL_TOKEN` is
the configured token, and `app/api/gateway.py` delegates to
`app.api.interface._auth_ok` instead of holding a copy. An empty token means
the API is open (the default, intended for local dev only) — set it before
exposing the service. Operator confirmations (`operator_confirmed: true`)
require a configured token plus valid auth.

## Startup Validation

`app/terminal_interface.py` registers a startup event that runs
`app.config.validate.validate_startup_config()`. If anything is wrong it
raises `RuntimeError` listing every problem, so the process never comes up
half-working or unauthenticated. Covered: environment value, log level, model
base URL (must be http(s)), `model_max_tokens > 0`, `model_temperature` in
[0, 2], and — production only — a terminal token that is present and at least
16 characters. `tests/test_config_validation.py` (13 tests) covers each rule,
the real pydantic `Settings`, and the boot path (boots in development, refuses
in production without a token). Set `ENVIRONMENT=production` plus a generated
token (`openssl rand -hex 32`) to exercise the guarded path — note the
variable is the unprefixed field name `environment`, not `MOON_ENV`, since
`Settings` declares no `env_prefix`.

## Code Structure

```
MOON/
├── main.py              # Entry point
├── engine.py            # Core agent engine
├── app/                 # Core application
│   ├── __init__.py
│   ├── voice.py         # TTS
│   ├── memory.py        # Memory system
│   └── ...
├── src/
│   ├── agents/          # 50+ specialist agents
│   │   ├── __init__.py
│   │   ├── base.py       # Base agent class
│   │   ├── general.py    # General-purpose agent
│   │   ├── cyber/        # Red-team agents
│   │   ├── research/     # Research agents
│   │   ├── coding/       # Coding agents
│   │   ├── security/     # Security agents
│   │   ├── voice/        # Voice agents
│   │   ├── admin/        # Admin agents
│   │   ├── creative/     # Creative agents
│   │   └── monitor/      # Monitor agents
│   └── tools/            # Tool registry
│       ├── __init__.py
│       ├── tools_core.py
│       ├── tools_pro.py
│       ├── tools_advanced.py
│       └── ...
├── tests/
├── deploy/               # systemd service files
├── scripts/              # Utility scripts
├── install.sh            # Installer
├── install_moon.py      # Python bootstrap
├── install_moon_full.py # Full installer
├── setup_wizard.py      # Config wizard
├── Makefile             # Build targets
└── pyproject.toml       # Package config
```

---

## Adding a New Tool

1. Add the tool function to `src/tools/tools_core.py`, `tools_pro.py`, or `tools_advanced.py`
2. Function must start with `_tool_` prefix
3. Include docstring with description
4. Register in the tool registry
5. Add a test in `tests/`
6. Rebuild the tool registry: the registration is auto-discovered via AST

Example:

```python
def _tool_my_new_tool(params: dict) -> dict:
    """Brief description of what this tool does.

    Args:
        params: dict with expected keys

    Returns:
        dict with result data
    """
    # implementation
    return {"result": "..."}
```

---

## Adding a New Agent

1. Create a new file in the appropriate `src/agents/` subpackage
2. Subclass the base agent
3. Implement the agent's capabilities
4. Register the agent
5. Add a test

---

## Code Style

- Python 3.10+ type hints where practical
- Docstrings on all public functions
- No hard-coded secrets — use environment variables
- Error handling: fail explicitly, never silently swallow errors

---

## Running the Linter

```bash
# ruff (CI-pinned version)
pip install ruff==0.17.3
ruff check app scripts tests main.py cli.py moon_terminal.py moon/
```

---

## Static Type Checks

CI runs two complementary checkers:

```bash
pip install mypy==2.4.0 pyrefly==1.5.0
mypy app
pyrefly check
```

`mypy app` must be clean. `pyrefly check` is enforced with a checked-in
baseline (`.pyrefly-baseline.json`) that records diagnostics from the
pre-existing codebase: **zero new diagnostics are allowed**. When you
intentionally introduce a new suppression, regenerate the baseline with
`pyrefly check --update-baseline --baseline .pyrefly-baseline.json` and
include the regenerated file in the same commit.

---

## Backups and Restore Drills

Backup and restore are scripted so a restore is always a rehearsal, never an assumption.

```bash
# timestamped copy of every state database + manifest (hashes, row counts, schema version)
python scripts/db_backup.py backup --out backups

# rehearse the restore: copies each backup aside, restores into a scratch location,
# compares integrity, row counts, table contents and schema version against the manifest,
# and proves the live files were not touched
python scripts/db_restore_drill.py --out backups --report reports/db_restore_drill.md
```

The drill exits non-zero if anything differs, so it is safe to run in CI or before a migration.

### Schema version

`data/executions.db` and `.ori/state.sqlite` carry a `schema_version` table recording the
schema shape they were created with (currently `1`). Without it a restore cannot distinguish
"same data, older schema" from "same data, new schema".

```bash
python scripts/db_version.py check                                  # read-only; exits 1 if unversioned
python scripts/db_version.py stamp --db data/executions.db           # writes, explicit path only
python scripts/db_version.py stamp --db data/executions.db --allow-live   # only after a backup
```

`stamp` refuses the two live state databases unless `--allow-live` is passed, so the live
stores are never migrated by accident. Stamping or migrating a live store is a schema change:
take a backup first, then re-run the drill before and after. The live stores were stamped on
2026-12-05 after the pre-stamp backup `backups/20261205T192618Z`; `check` now reports
`schema_version=1` and exits 0, and the post-stamp restore drill passed. Repeat the backup →
stamp → drill sequence for any future migration.

---

## Submitting Changes

```bash
git add .
git commit -m "desc: what changed and why"
git push origin HEAD
```

Run tests before pushing:

```bash
make test
```
