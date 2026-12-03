# REQUIREMENTS_TRACEABILITY.md — README claims → code → test → evidence

Rule: a claim is **closed** only when it has a location, a test (or a live
probe), and an artifact in `reports/`. Anything else is open by definition.

## R-01 39 specialist agents

- Claim: README describes a "Neural Brain Command Center" with 39 specialist agents.
- Location: `app/agents/` (48 Python modules, 4 subdirectories); factory writes to `data/agents/staging` (430 entries).
- Test: `tests/unit/test_v13_additive_extensions.py`; no test asserts the number 39.
- Evidence: counts above; definition of "specialist" is not pinned.
- Status: **Open — definition needed.** Either the README number changes or a
  canonical registry with an explicit count is added. Do not keep quoting 39
  without a source.

## R-02 Per-agent isolated memory

- Claim: each agent has isolated memory.
- Location: `app/agents/` memory modules, `app/memory/`.
- Test: none found that asserts isolation between two agents.
- Evidence: storage abstraction exists.
- Status: **Open — unverified.** Needs a two-agent isolation test.

## R-03 Connected-agent task submission with permission gating

- Claim: tasks can be submitted between connected agents with permission gating.
- Location: `app/agents/communication_protocol.py`, `app/api/`.
- Test: gateway auth tests exist (`tests/unit/test_gateway_auth_binding.py`); the
  full submit→gate→result flow is not executed here.
- Status: **Partial — code present, E2E not run.**

## R-04 Auto-learning

- Claim: the system learns automatically.
- Location: `app/learning/`, `app/evaluation/`.
- Test: none that demonstrates a learning cycle end to end.
- Status: **Partial — unverified.** Define the learning trigger and acceptance metric.

## R-05 GitHub integration

- Claim: GitHub integration (search/file retrieval) is available.
- Location: connector layer.
- Test: none (requires credentials; not attempted by design).
- Status: **Unverified by necessity.** Document the required env var and fail
  closed when absent.

## R-06 `moon terminal` REPL

- Location: `moon/`, `main.py`.
- Test: rebuild smoke checks include terminal startup.
- Status: **Closed** (rebuild log).

## R-07 HTTP API + browser HUD

- Location: `app/api/interface.py`, `app/terminal_interface.py`, `web/moon_terminal.html`.
- Test/probe: `GET /api/health` → 200 (live), 86 routes registered.
- Status: **Closed for the health surface; HUD interaction unverified.**

## R-08 Rebuild reproducibility

- Location: `Makefile:188`, `scripts/rebuild.sh`.
- Test: rebuild script (venv → deps → install → arrange → compile → pytest → 21 smoke → extensions).
- Evidence: `reports/rebuild-20261203-224424.log` (`REBUILD OK`).
- Status: **Closed** for the current commit.

## R-09 Auth on command surfaces

- Claim: command execution is gated when a token is configured.
- Location: `app/terminal_interface.py:196`,199.
- Test: `tests/unit/test_terminal_token_config.py`, `test_gateway_auth_binding.py`.
- Status: **Closed** (tests pass as part of the 1057).

## R-10 Voice

- Claim: README does **not** promise a voice CLI.
- Location: `app/voice.py`, `app/voice_engine.py`.
- Test: none.
- Status: **Gap** — either wire a `voice status`/`voice say` command or mark
  unsupported in the README. Currently honest-but-incomplete.

## R-11 Data durability / backup

- Claim: not documented anywhere (absence is the finding).
- Location: `data/executions.db`, `.ori/state.sqlite`.
- Test: none.
- Status: **Missing.** Add backup/restore and a schema version before any
  destructive operation on these files.

## R-12 Dependency reproducibility

- Claim: install from `requirements.txt` (ranges only).
- Test: rebuild from clean venv is the real test; last rebuild used existing env.
- Status: **Partial.** Add a lock/constraints file and a clean-venv install step.

## Summary

| ID | Status |
| --- | --- |
| R-01 | Open (definition) |
| R-02 | Open (unverified) |
| R-03 | Partial (no E2E) |
| R-04 | Partial (no cycle test) |
| R-05 | Unverified (credentials) |
| R-06 | Closed |
| R-07 | Closed (health) / HUD unverified |
| R-08 | Closed |
| R-09 | Closed |
| R-10 | Gap |
| R-11 | Missing |
| R-12 | Partial |

Counts: 4 closed, 4 partial, 1 gap, 1 missing, 1 open, 1 unverified-by-necessity.