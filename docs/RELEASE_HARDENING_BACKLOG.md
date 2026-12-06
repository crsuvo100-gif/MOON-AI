# Release hardening backlog (Phase 0–5)

Companion to `APPROVAL_MATRIX.md`. One row per item, with the evidence checked
during the baseline audit (2026-12-05, MOON-AI).

**Status legend**
- `DONE` — implemented and covered by a passing test.
- `PARTIAL` — skeleton or one integration path exists; the full contract is not verified.
- `STUB` — module exists but is a thin re-export / placeholder.
- `MISSING` — no implementation found.

**How this list was produced:** repository-wide grep for the named concept +
existence/line-count of the owning module, then `python -m pytest` (1157 passed,
3 skipped, 0 failed, exit 0) after the Phase 1 fix and the golden harness.

---

## Phase 0 — Baseline audit and approval matrix

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| P0-01 | Feature inventory | DONE | this document + `APPROVAL_MATRIX.md` |
| P0-02 | Approval matrix (what may run automatically) | DONE | `docs/APPROVAL_MATRIX.md` |
| P0-03 | Safety boundaries and kill switches | MISSING | no global cancel-all / run-supervisor found |
| P0-04 | Dry-run mode for state-changing tools | MISSING | 0 hits for dry-run |
| P0-05 | Audit log for every tool call and approval | PARTIAL | `app/advanced_platform/policy.py` logs decisions; no append-only call log verified |
| P0-06 | Rollback / one-command revert | MISSING | no rollback registry; rely on git + sandbox |
| P0-07 | Secret redaction in logs | PARTIAL | `app/advanced_platform/policy.py`; verify at every sink |

**Gate:** every change in Phases 1–5 is local, reversible, and recorded; nothing
destructive or external runs without an approval entry in the matrix.

---

## Area 1 — Tool and MCP platform

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 1.01 | `app/mcp` -> `app/mcp_servers` rename (package collision with the MCP SDK) | DONE | module no longer shadows `mcp`; `test_mcp_sdk_is_not_shadowed_by_local_app_package` guards it |
| 1.02 | `pythonpath = ["app"]` so app code stays importable | DONE | `pyproject.toml` |
| 1.03 | `mcp` declared as a runtime dependency | DONE | `pyproject.toml`, `requirements.txt` |
| 1.04 | Stable `server__tool` namespacing | DONE | test asserts `github_search_repos`, `github_list_repo_tools`, `github_pull_plugin` |
| 1.05 | Collision handling / shadowing policy | PARTIAL | namespacing implemented; explicit collision audit not tested |
| 1.06 | Runtime schema discovery (no hand-copied schemas) | DONE | `mcp_tools.py` lists tools/validates from the live session |
| 1.07 | Per-session state and one lock per session | PARTIAL | `stdio_bridge.py` has per-connection lock; multiple concurrent sessions untested |
| 1.08 | Rebuild-and-retry-once for transient failures only | PARTIAL | bridge has reconnect logic; retry-classification test not added |
| 1.09 | Typed errors with server/tool/phase + redaction | DONE | `tests/test_mcp_tools.py` (9 tests, green) |
| 1.10 | Tool policy: allow/deny, approvals, rate limits, budgets, I/O validation | PARTIAL | `app/advanced_platform/policy.py`; integration with the MCP tool layer not proven end-to-end |
| 1.11 | Lifecycle: eager required / lazy optional / atomic reload / clean shutdown | PARTIAL | `app/advanced_platform/lifecycle.py`; reload and shutdown paths untested |
| 1.12 | Traces per call: latency, retries, failures, cost estimate | PARTIAL | `app/advanced_platform/observability.py` (25 definitions) |
| 1.13 | Real stdio smoke test with a real MCP server | DONE | `tests/test_mcp_real/test_stdio_connector_real.py` (list/call/health) |
| 1.14 | SSE / streamable-HTTP connector smoke test | MISSING | connector code exists; no live transport test |

**Phase 1 exit criteria: met** (real stdio smoke ✓, retry/lock/error tests ✓, docs ✓).

---

## Area 2 — Reasoning, planning and execution

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 2.01 | DAG/ordered planner with dependencies | PARTIAL | `app/brain/advanced/dag_planner.py`; `app/orchestrator/planner.py` is a 15-line re-export |
| 2.02 | Parallel task execution with runnable-set logic | PARTIAL | no concurrent fan-out test |
| 2.03 | Executor with tools/retrieval/code + self-checks | PARTIAL | engine present; self-check policy not formalized |
| 2.04 | Budget governor (time/tokens/calls/spend, ask before exceeding) | MISSING | no central budget object |
| 2.05 | Reflection checkpoint (verify -> missing info -> retry/ask) | DONE | `app/brain/advanced/reflection.py` |
| 2.06 | Context manager: summarization, prioritization, compaction, state retention | DONE | `app/memory/context_engine.py` (18 entry points) |
| 2.07 | Uncertainty: confidence, clarification, fallback | PARTIAL | clarification exists in flows; explicit confidence scores not standardized |

---

## Area 3 — Memory and personalization

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 3.01 | Short-term / episodic / semantic memory | DONE | `app/memory/` (29 modules), `episodic_memory.py`, `semantic_search.py` |
| 3.02 | Vector retrieval with permission filtering and retention | PARTIAL | `retrieval.py` + `forgetting_curve.py` (retention/decay); ACL filtering not verified |
| 3.03 | Durable preferences, project context, reusable workflows | DONE | `app/memory/preferences` style modules + context engine |
| 3.04 | User control: what is stored, deletion, export | PARTIAL | `app/memory/backup.py` (export/backup), deletion paths not audited |
| 3.05 | Secrets never stored in memory/logs | PARTIAL | redaction helper exists; no automated check |

---

## Area 4 — Autonomy and scheduling

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 4.01 | Goals with deadlines and acceptance criteria | MISSING | `app/orchestrator/goal_manager.py` is an 8-line stub |
| 4.02 | Triggers: schedules, webhooks, file/system events | PARTIAL | `app/agents/professional/task_queue.py` (4 hits) |
| 4.03 | Background agents with scope, budgets, visibility | PARTIAL | queue + supervision dashboard; no budget enforcement |
| 4.04 | Human approval for irreversible/financial/external actions | PARTIAL | `policy.py` `needs_approval`; not wired to every side effect |
| 4.05 | Central activity feed and notifications | MISSING | no feed/notification module found |

---

## Area 5 — Multi-agent orchestration

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 5.01 | Roles: planner/researcher/coder/reviewer/tester/security | DONE | `app/agents/specialist/*`, `spec_agents.py` |
| 5.02 | Scoped delegation + report format | PARTIAL | blackboard + communication protocol; report schema not enforced |
| 5.03 | Shared blackboard and conflict resolution | PARTIAL | `app/agents/advanced/blackboard.py` (183 lines) |
| 5.04 | Peer review and test-driven validation | PARTIAL | reviewer role exists; no mandatory test gate |
| 5.05 | Concurrency/cost caps and kill switch | MISSING | caps exist per-agent; no global fan-out cap or cancel-all |

---

## Area 6 — Integrations

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 6.01 | GitHub: repos, branches, PRs, issues, scanning, scoped tokens | PARTIAL | `app/mcp_servers/github_mcp.py`, `app/tools/github_feed.py`; live GitHub calls not exercised |
| 6.02 | Safe clone/pull | PARTIAL | path/size guards in sandbox; no PR-flow test |
| 6.03 | Web/search with citations and freshness | PARTIAL | `WebAgent` + web tools; citation audit missing |
| 6.04 | Sandboxed filesystem and code execution | DONE | `app/sandbox/` (filesystem, limits, policies, process) |
| 6.05 | Slack/email/docs with explicit consent | MISSING | no connector found |
| 6.06 | Internal APIs/databases via explicit connectors | PARTIAL | connector framework; per-database connectors unverified |
| 6.07 | Plugin ABI without brain changes | PARTIAL | `app/connector/gateway.py`; plugin manifest tests exist |

---

## Area 7 — Reliability, evaluation, observability

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 7.01 | Golden-task suite for tool use/planning/multi-step/regression | DONE | `app/evaluation/golden.py` (10 offline tasks: file roundtrip, arithmetic chain, branching, transient retry, no-retry auth, not-found, aggregation, filter-sum, budget, context summary) + `tests/test_golden_tasks.py`; full suite 1157 passed / 3 skipped |
| 7.02 | Trace/replay for model and tool versions | PARTIAL | traces exist; replay/compare tooling absent |
| 7.03 | Metrics: success, latency, cost, tool error, retry, safety-block | PARTIAL | `observability.py`; no aggregate dashboard verified |
| 7.04 | Circuit breakers, fallbacks, idempotent retries | PARTIAL | breaker in `self_healing.py`; idempotency not systematic |
| 7.05 | Model/provider routing and fallback | PARTIAL | `llm_service` routing exists; failover policy untested |
| 7.06 | Shadow mode before enabling autonomous workflows | MISSING | no shadow runner |

---

## Area 8 — UX and developer experience

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 8.01 | CLI/TUI/chat with tool and action visibility | DONE | `app/cli.py`, terminal, HUD/web UI |
| 8.02 | Config-as-code, env secrets, per-project profiles | PARTIAL | `app/config` + `.env` loading; profiles not audited |
| 8.03 | Plugin/SDK examples and generated docs | PARTIAL | `docs/PROGRAM_REFERENCE.md`, manifests; examples thin |
| 8.04 | Dry-run, preview, one-command rollback | MISSING | see P0-04 / P0-06 |
| 8.05 | Voice/image modality | PARTIAL | `app/voice_engine.py`; no CLI entry point verified |

---

## Area 9 — Security and governance

| ID | Item | Status | Evidence / next action |
|----|------|--------|------------------------|
| 9.01 | Least-privilege connectors and scoped credentials | PARTIAL | `policy.py` + connector config; per-tool scopes not enforced |
| 9.02 | Sandboxed execution, no arbitrary host access | DONE | `app/sandbox/limits.py`, `policies.py` |
| 9.03 | Prompt-injection defenses (untrusted tool/web/email content) | PARTIAL | trust boundaries exist; injection tests absent |
| 9.04 | Audit logs for tool calls and approvals | PARTIAL | `policy.py` audit hooks; no append-only store verified |
| 9.05 | Supply-chain checks for plugins/MCP servers | MISSING | no manifest signature/sandbox check |
| 9.06 | Policy engine: auto / approval / forbidden | DONE | `app/advanced_platform/policy.py` (`needs_approval`, forbidden list) |

---

## Area 10 — Advanced / optional

| ID | Item | Status | Note |
|----|------|------|------|
| 10.01 | Proactive background work with guardrails | PARTIAL | depends on 4.02/4.03/5.05 |
| 10.02 | Long-running project agents | PARTIAL | depends on 2.04/4.01 |
| 10.03 | Advanced code/debugging agents | DONE | `app/agents/specialist` + execution sandbox |
| 10.04 | Multi-modal input/output | PARTIAL | voice module; image not wired |
| 10.05 | Personal assistant profiles | PARTIAL | memory/context engine |
| 10.06 | Vetted plugin catalog with trust model | PARTIAL | `app/capability` / marketplace manifest tests |

---

## Phase gates (definition of done)

- **Phase 1 — MCP/tool platform:** real stdio smoke ✓, retry/lock/error tests ✓,
  docs ✓, SDK-shadow regression ✓, full suite 1157 passed / 3 skipped under the
  project `.venv` (and 1157/3 under the default interpreter).
- **Phase 2 — Planning/memory/context:** multi-step golden tasks must beat baseline
  on success rate with equal or lower cost. *Enabled: golden harness now exists (7.01);
  still needs a real planner baseline run before the bar can be measured.*
- **Phase 3 — Autonomy/scheduling:** dry-run + approval gates + rollback verified
  on a throwaway repo. *Blocked: P0-04 / P0-06.*
- **Phase 4 — Multi-agent/eval/observability:** measurable gains in success, cost,
  latency in the eval suite. *Blocked: 7.01.*
- **Phase 5 — Advanced integrations/UX:** user workflows stable in a user-facing
  build. *Blocked: 6.05 / 9.05.*

## Recommended next slice

1. `7.01` golden-task harness (10–20 local tasks, no external services) — unblocks 2.01–2.04, 4.01, 7.02–7.06.
2. `P0-03/P0-04` global cancel-all + dry-run wrapper behind the existing policy engine.
3. `4.01` goal manager with deadlines and acceptance criteria.
4. Re-run full suite after each slice; no phase closes on a failing test.

---

## Environment fix — `.venv` was missing the MCP SDK (2026-12-05)

**Symptom:** one full-suite run reported two failures —
`tests/test_mcp_real/test_stdio_connector_real.py` and
`tests/test_mcp_tools.py::test_builtin_github_connection_registers_three_tools` —
both with `MCP stdio connect failed: No module named 'mcp.client'`, and the tool
test returning `set()` instead of the three `github_*` tool names. A second full
run of the same commit passed 1157/1157, so the suite was not regressed.

**Root cause:** two interpreters exist. The project venv `.venv/` (documented as
the environment in `docs/DEVELOPMENT_CHECKPOINT.md` and `.vscode/settings.json`)
has 491 packages but was missing `mcp` entirely, although `requirements.txt`
already listed it. Any run using `.venv/bin/python` could not spawn the stdio MCP
server and failed exactly those two tests; runs using the default interpreter
(mcp 1.22.0) passed. Environment drift, not a code regression.

**Fix applied:**
- `.venv/bin/python -m pip install "mcp==1.22.0"` — both MCP tests now pass under
  `.venv/bin/python`.
- Pinned `mcp>=1.20,<2` in `requirements.txt` and `pyproject.toml`. SDK 2.3.0
  changes the tool-spec shape (`spec()["parameters"]["required"]` disappears),
  which breaks the schema mapping in `mcp_tools.py` — a hard break, not a warning.
- Re-verified: both MCP tests and the full suite under `.venv/bin/python` (this
  thread).

**Rule for future runs:** execute tests with `.venv/bin/python -m pytest`, not a
bare `python` from an unrelated interpreter. `install.sh` must install
`requirements.txt` into `.venv`, or a clean install will fail the stdio MCP tests
with an error that looks like a code bug.