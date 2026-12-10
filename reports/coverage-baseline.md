# Coverage baseline — RC-02

Recorded: fast tier only (the default `addopts` marker: `not slow and not e2e`).

```
.venv/bin/python -m pytest tests -q --cov=app --cov-report=term-missing \
    --cov-report=json:/tmp/cov-app.json
```

## Result

- Files measured: 360
- Statements: 36,494
- Missed: 17,952
- **Total: 51%**

Re-measured after the R-02 backup/restore change (17 tests, `app/runtime/backup.py` now carries the manifest version rows for `.sqlite` and `.db` stores, the drift warning, hot-WAL-consistent copies and stale-sidecar dropping): 36,688 statements / 17,960 missed / 51% (51.04%, floor met). No regression; `app/runtime/backup.py` measures 84% overall, with the remainder in defensive branches and the CLI entry point that the fast tier does not exercise.

Top ten files by uncovered lines:

| File | Missed | Coverage |
| --- | --- | --- |
| `app/terminal_interface.py` | 1402 | 14% |
| `app/brain/orchestrator.py` | 1245 | 18% |
| `app/brain/build_all.py` | 327 | 19% |
| `app/connector/cyclone_router.py` | 292 | 18% |
| `app/connector/universal_agent_connector.py` | 275 | 58% |
| `app/terminal/repl.py` | 236 | 15% |
| `app/voice_engine.py` | 227 | 18% |
| `app/memory/cloud_store.py` | 227 | 18% |
| `app/terminal/pty_manager.py` | 212 | 14% |
| `app/memory/advanced/clustering.py` | 186 | 23% |

Security-critical modules are in better shape than the aggregate:

| File | Coverage | Statements |
| --- | --- | --- |
| `app/advanced_platform/redaction.py` | 84% | 71 / 85 |
| `app/config/logging.py` | 77% | 17 / 22 |

## Why the aggregate is low, and why there is no threshold yet

The gaps are concentrated where the fast tier cannot run without harness work:
a PTY for `app/terminal/*`, a recorded model double for `app/brain/orchestrator.py`,
and tool/network mocks for the connector and cloud-store modules. That is a harness
cost, not evidence that those paths are broken.

A single repo-wide gate would be gamed or ignored at this number, so RC-02 stays at
"baseline recorded, threshold not set". A staged gate is the next useful step:

1. `app/config/` and `app/advanced_platform/` ≥ 80% (both are already ≥ 77%)
2. `app/brain/orchestrator.py` and `app/api/` ≥ 60% after R-06 (R-06 adds an E2E
   flow with a deterministic test double, which is exactly what those files need)
3. re-baseline after R-06, then set the first repo-wide threshold from the new number

Tooling note: `pytest-cov` was installed into the dev venv for this measurement.
It is not a runtime dependency; add it to the dev requirements if the baseline is
kept current.