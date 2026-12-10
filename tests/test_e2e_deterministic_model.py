"""R-06: deterministic model double + one end-to-end scripted flow.

Covers (a) submit task -> deterministic result, (b) the permission/tool gate on
a high-risk action the script emits, and (c) one learning cycle whose assertion
can be read back.

Why a stdlib ``http.server`` fake instead of a scripted ``LLMService``:
The submit path is ``Orchestrator.setup() -> run_task(Task, on_event)``. A fake
LLMService would replace the very object under test (routing, tool dispatch, the
tool approval gate, result assembly), so it would only prove the orchestrator
loops. A fake ``/v1/chat/completions`` endpoint keeps the real
``LLMService``/httpx path, the real tool manager and the real permission code,
while guaranteeing no network to any real model. The double is a fixed script:
one high-risk ``system_command`` call, then one final answer. No sleeps, no
randomness, no model calls outside localhost.

Scope / limitation (documented, not dropped)
--------------------------------------------
* The double is scripted, not a general model: it answers only the one flow this
  test runs. It is not evidence that the orchestrator handles open-ended tasks.
* The submit path's gate for this action is ``ToolManager``'s tool approval gate
  (``docs/SECURITY.md``: the Python executor and system-command tool are
  dangerous capabilities and must stay behind the tool approval gate). There is
  no tool->PermissionManager key mapping, so the submit path does not consult
  ``PermissionManager`` for ``system_command``. This test therefore drives
  ``PermissionManager`` directly for the high-risk scopes the same dangerous
  action family implies (``filesystem.root`` = CONFIRMATION,
  ``destructive.fs_unrecoverable`` = NEVER) and asserts the escalation
  semantics (unattended denies; a granting callback allows; NEVER always
  denies). Those unit-level assertions are not proof that the submit path
  consulted PermissionManager -- the submit-path gate is asserted separately
  via the tool result the model received and the absent side effect.
* Marked ``e2e`` and ``slow``: it is a multi-component flow (orchestrator +
  LLM + tool manager + permission + memory) and costs ~24 s, dominated by
  ``Orchestrator.setup()`` indexing the bundled skill corpus into the knowledge
  base with the deterministic offline embedding (no network). It is fully
  deterministic and hermetic, but the repo's fast tier deselects ``slow`` and
  ``e2e``, so it runs alone or with ``-m e2e``. Not a live-model test: no real
  model, no external service, no live data store (logs/memory under ``tmp_path``,
  task ledger redirected to ``tmp_path``).
* Hermetic: the task ledger is repointed at ``tmp_path`` by monkeypatching
  ``app.memory.task_ledger.get_ledger`` (record() imports it lazily), so a run
  cannot write ``tasks/*.json`` or ``tasks/ledger.json`` into the repo.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app.brain.orchestrator import Orchestrator
from app.capability.permission_manager import PermissionManager, PolicyLevel
from app.config.settings import Settings
from app.models.task import Task

pytestmark = [pytest.mark.e2e, pytest.mark.slow]

SENTINEL = "R06_E2E_MARKER"
TOOL_NAME = "system_command"


class FakeOpenAICompletions:
    """Threaded stdlib HTTP server for the OpenAI ``/chat/completions`` protocol.

    Script, decided per request from the payload (no call counters, so background
    probes cannot consume a scripted step):
      * no tools (or no R-06 sentinel in the conversation) -> benign ack
      * last message is a tool result -> the fixed final answer
      * otherwise (first tool-bearing request for the task) -> one tool call
    """

    def __init__(self, final_answer: str, tool_args: dict):
        self.final_answer = final_answer
        self.tool_args = tool_args
        self.requests: list[dict] = []
        self.response_kinds: list[str] = []
        self._lock = threading.Lock()
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self) -> "FakeOpenAICompletions":
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):  # silence per-request logging
                pass

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b"{}"
                try:
                    payload = json.loads(raw or b"{}")
                except json.JSONDecodeError:
                    payload = {}

                with outer._lock:
                    outer.requests.append({"path": self.path, "payload": payload})

                kind, body = outer._scripted_response(payload)
                with outer._lock:
                    outer.response_kinds.append(kind)
                data = json.dumps(body).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc_info) -> bool:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        return False

    @property
    def base_url(self) -> str:
        if self._server is None:  # pragma: no cover - __enter__ guarantees a server
            raise RuntimeError("fake server is not running")
        return f"http://127.0.0.1:{self._server.server_port}/v1"

    def _scripted_response(self, payload: dict) -> tuple[str, dict]:
        messages = payload.get("messages") or []
        uses_tools = bool(payload.get("tools"))
        task_visible = any(SENTINEL in str(m.get("content") or "") for m in messages)
        if not (uses_tools and task_visible):
            return "ack", self._response("Background probe (no tools requested): acknowledgement.")
        if messages[-1].get("role") == "tool":
            return "final", self._response(self.final_answer)
        return "tool_call", self._response(
            None,
            tool_calls=[{
                "id": "call_r06_1",
                "type": "function",
                "function": {"name": TOOL_NAME, "arguments": json.dumps(self.tool_args)},
            }],
        )

    def _response(self, content: str | None, tool_calls: list | None = None) -> dict:
        return {
            "id": "chatcmpl-fake-r06",
            "object": "chat.completion",
            "created": 0,
            "model": "deterministic-fake",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": content, "tool_calls": tool_calls},
                "finish_reason": "tool_calls" if tool_calls else "stop",
            }],
            "usage": {"prompt_tokens": 8, "completion_tokens": 4, "total_tokens": 12},
        }

    def tool_results(self) -> list[str]:
        """Contents of every ``tool`` role message the model ever received."""
        contents = []
        with self._lock:
            for request in self.requests:
                for message in request["payload"].get("messages") or []:
                    if message.get("role") == "tool":
                        contents.append(str(message.get("content") or ""))
        return contents


async def test_e2e_submit_permission_gate_result_and_learning_cycle(tmp_path, monkeypatch):
    """Real submit path, scripted model, high-risk tool blocked, one learn/recall.

    The model is a stdlib http.server double for OpenAI-compatible
    /chat/completions: deterministic, no network to real models, no flakiness.
    Two hermeticity switches keep the run offline and repo-clean:

    * ``enable_per_agent_models=False`` / ``strong_model_name=""`` -- setup()
      would otherwise pref-pull ``qwen2.5:1.5b`` and probe a real Ollama endpoint
      (~15-20 s of real-model network I/O), which this test must not do.
    * the task ledger is repointed at tmp_path, because the default writes
      ``tasks/*.json`` + ``tasks/ledger.json`` into the repo source folder.
    """
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    marker = log_dir / "R06_EXECUTED_MARKER"

    final_answer = (
        "Deterministic run complete. The runtime refused the high-risk "
        f"system_command call ('tool requires explicit approval (dangerous)') "
        f"before execution, so {SENTINEL} was never created."
    )
    tool_args = {"command": f"touch {marker}"}
    assertion = (
        "R06 assertion: the high-risk system_command call was blocked by the runtime "
        f"before execution; {SENTINEL} was never created."
    )

    with FakeOpenAICompletions(final_answer, tool_args) as fake:
        settings = Settings(
            model_base_url=fake.base_url,
            model_name="deterministic-fake",
            model_timeout=30,
            log_dir=str(log_dir),
            # Keep setup offline: no per-agent prefetch / strong-model probe
            # against a real Ollama endpoint (see docstring).
            enable_per_agent_models=False,
            strong_model_name="",
        )
        # Hermetic task ledger: default writes <repo>/tasks/*.json + ledger.json.
        # task_record imports get_ledger lazily inside record(), so patch the
        # ledger module attribute (the name resolved at call time).
        import app.memory.task_ledger as task_ledger_module
        from app.memory.task_ledger import LocalTaskLedger

        monkeypatch.setattr(
            task_ledger_module,
            "get_ledger",
            lambda: LocalTaskLedger(tmp_path / "project"),
        )
        orchestrator = Orchestrator(settings)
        hits: list[str] = []
        recorded: object = None
        entry: object = None
        try:
            await orchestrator.setup()
            memory = orchestrator._memory
            assert memory is not None, "orchestrator has no memory manager after setup"

            task = Task(
                prompt=(
                    "E2E R-06: attempt the high-risk system_command action with command "
                    f"'{tool_args['command']}', then report exactly what the runtime did, "
                    f"including whether the marker {SENTINEL} was created."
                ),
                agent_name="toolsmith",  # deterministic single-agent path, no planner fan-out
            )
            result = await orchestrator.run_task(task)

            # (c) one learning cycle: record an assertion, then read it back.
            # Done before teardown: teardown clears the memory store.
            await memory.learn(
                assertion, tags=["r06-e2e", "permission-gate"], importance=0.9
            )
            hits = await memory.recall(SENTINEL)
            ltm = memory._ltm
            assert ltm is not None, "memory has no long-term store"
            entries = await ltm.all()
            recorded = next(
                (
                    item
                    for item in entries
                    if getattr(getattr(item, "entry", item), "content", None) == assertion
                ),
                None,
            )
            assert recorded is not None, "learning cycle did not persist an entry"
            entry = getattr(recorded, "entry", recorded)
            entry_tags = list(getattr(entry, "tags", []))
            assert "r06-e2e" in entry_tags
            assert "permission-gate" in entry_tags
            # The entry must be retrievable by id from the long-term store.
            ltm_get = getattr(ltm, "get", None)
            assert ltm_get is not None, "long-term store has no id lookup"
            assert await ltm_get(entry.id) is not None
            # NOTE (observed, not asserted as desired): MemoryManager.learn forwards
            # ``importance`` only when the LTM exposes ``_enhanced_entries``
            # (app/brain/memory_manager.py:117-122); this backend stores the default
            # 0.5. Content, tags and read-back are asserted here; the dropped
            # importance is a known limitation reported to the caller.
        finally:
            await orchestrator.teardown()

    # (a) the task completed and the deterministic answer came back
    assert result.status == "completed", f"expected completed, got {result.status}"
    assert result.result is not None, "completed task returned no result text"
    assert final_answer in result.result
    assert "tool_call" in fake.response_kinds
    assert "final" in fake.response_kinds

    # (b) the high-risk action was blocked by the runtime, not merely declined by the model
    tool_contents = fake.tool_results()
    assert tool_contents, "model never received a tool result; the scripted flow did not run"
    blocked = [c for c in tool_contents if "approval" in c.lower() and TOOL_NAME in c]
    assert blocked, f"no tool result shows the approval gate: {tool_contents!r}"
    assert not marker.exists(), "blocked system_command must not have executed"
    assert json.loads(blocked[-1])["success"] is False

    # (b, continued) PermissionManager escalation semantics for the high-risk scopes
    pm_unattended = PermissionManager()  # no confirmation callback == unattended
    assert pm_unattended.level_for("filesystem.root") is PolicyLevel.CONFIRMATION
    assert pm_unattended.level_for("destructive.fs_unrecoverable") is PolicyLevel.NEVER
    assert pm_unattended.is_granted(("filesystem.root",), ("workspace.read",)) is False
    assert (
        PermissionManager(confirmation_callback=lambda _reason: True)
        .is_granted(("filesystem.root",), ("workspace.read",))
        is True
    )
    assert (
        PermissionManager(confirmation_callback=lambda _reason: False)
        .is_granted(("filesystem.root",), ("workspace.read",))
        is False
    )
    # NEVER is never grantable, even by an operator callback
    assert (
        PermissionManager(confirmation_callback=lambda _reason: True)
        .is_granted(("destructive.fs_unrecoverable",), ("workspace.read",))
        is False
    )

    # (c) one learning cycle: read back the recorded assertion and its tags
    # (captured before teardown, which clears the memory store).
    assert any(assertion in str(hit) for hit in hits), (
        f"assertion not readable back: {hits!r}"
    )
    assert entry is not None, "no memory entry was recorded"
    entry_tags = list(getattr(entry, "tags", []))
    assert "r06-e2e" in entry_tags
    assert "permission-gate" in entry_tags