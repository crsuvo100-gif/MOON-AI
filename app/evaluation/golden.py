"""Golden-task harness for tool use, planning, budgets and error policy.

Deterministic, offline, no model and no network: each task runs a scripted
sequence of tool calls against a tiny in-memory/file-backed world, then checks
the observable result. Scoring reuses :class:`app.runtime.evaluation.EvaluationEngine`.

The suite exists so that planning/tool/retry/budget regressions are caught
without spending tokens or touching external services.
"""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from app.runtime.evaluation import EvaluationEngine


class ToolError(Exception):
    """Base class for typed tool failures."""

    phase = "tool"


class NotFoundError(ToolError):
    phase = "tool-not-found"


class SchemaError(ToolError):
    phase = "schema"


class AuthError(ToolError):
    phase = "auth"


class BudgetExceeded(ToolError):
    phase = "budget"


class TransientError(ToolError):
    phase = "transient"


@dataclass
class Call:
    tool: str
    args: dict[str, Any]
    outcome: str  # ok | error
    error: str | None = None
    attempt: int = 1


class World:
    """Minimal world with the tools the golden tasks use."""

    def __init__(self, root: Path, max_calls: int = 10) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_calls = max_calls
        self.calls: list[Call] = []
        self.failures: dict[str, int] = {}  # tool -> remaining transient failures
        self.fixed_errors: dict[str, Exception] = {}

    def _record(self, tool: str, args: dict[str, Any], outcome: str,
                error: str | None = None, attempt: int = 1) -> None:
        self.calls.append(Call(tool, args, outcome, error, attempt))

    def _guard(self, tool: str) -> None:
        if len(self.calls) >= self.max_calls:
            raise BudgetExceeded(f"tool budget of {self.max_calls} exhausted")

    def call(self, tool: str, *args: Any, **kwargs: Any) -> Any:
        if tool == "read":
            self._guard("read")
            name = args[0] if args else kwargs.get("name")
            path = self.root / str(name)
            if not path.exists():
                self._record("read", {"name": name}, "error", "not found")
                raise NotFoundError(f"no such file: {name}")
            text = path.read_text(encoding="utf-8")
            self._record("read", {"name": name}, "ok")
            return text

        if tool == "write":
            self._guard("write")
            name, content = args[0], args[1]
            (self.root / str(name)).write_text(str(content), encoding="utf-8")
            self._record("write", {"name": name}, "ok")
            return len(str(content))

        if tool == "add":
            self._guard("add")
            self._fail_if_fixed("add")
            result = int(args[0]) + int(args[1])
            self._record("add", {"a": args[0], "b": args[1]}, "ok")
            return result

        if tool == "echo":
            self._guard("echo")
            self._fail_if_fixed("echo")
            self._record("echo", {"text": args[0] if args else kwargs.get("text")}, "ok")
            return args[0] if args else kwargs.get("text")

        if tool == "lookup":
            self._guard("lookup")
            self._fail_if_fixed("lookup")
            key = args[0] if args else kwargs.get("key")
            if key is None:
                self._record("lookup", {}, "error", "missing key")
                raise SchemaError("lookup requires a key")
            self._record("lookup", {"key": key}, "ok")
            return str(key).split(":")[-1]

        if tool == "sum_evens":
            self._guard("sum_evens")
            self._fail_if_fixed("sum_evens")
            values = args[0] if args else kwargs.get("values", [])
            self._record("sum_evens", {"n": len(values)}, "ok")
            return sum(v for v in values if v % 2 == 0)

        if tool == "summarize":
            self._guard("summarize")
            self._fail_if_fixed("summarize")
            items = args[0] if args else kwargs.get("items", [])
            self._record("summarize", {"n": len(items)}, "ok")
            return items[-1] if items else ""

        self._record(tool, {"args": list(args)}, "error", "tool not found")
        raise ToolNotFound(tool)  # type: ignore[name-defined]

    def _fail_if_fixed(self, tool: str) -> None:
        err = self.fixed_errors.get(tool)
        if err is not None:
            self._record(tool, {}, "error", str(err))
            raise err
        remaining = self.failures.get(tool, 0)
        if remaining > 0:
            self.failures[tool] = remaining - 1
            self._record(tool, {}, "error", "transient")
            raise TransientError(f"{tool} transient failure")

    def call_with_retry(self, tool: str, *args: Any, transient_attempts: int = 1, **kwargs: Any) -> Any:
        """Retry transient failures once; never retry auth/schema/not-found/budget."""
        last: Exception | None = None
        for attempt in range(1 + transient_attempts):
            try:
                return self.call(tool, *args, **kwargs)
            except ToolError as exc:
                last = exc
                if exc.phase not in {"transient"}:
                    raise
                if attempt >= transient_attempts:
                    break
        raise last  # type: ignore[misc]


class ToolNotFound(NotFoundError):
    pass


@dataclass
class Task:
    id: str
    description: str
    run: Callable[[World], dict[str, Any]]
    max_calls: int = 10


def _task_file_roundtrip(world: World) -> dict[str, Any]:
    world.call("write", "a.txt", "golden-1")
    text = world.call("read", "a.txt")
    return {"correct": text == "golden-1", "facts": [f"read back {text!r}"]}


def _task_arithmetic(world: World) -> dict[str, Any]:
    first = world.call("add", 2, 3)
    total = world.call("add", first, 4)
    return {"correct": total == 9, "facts": [f"2+3+4={total}"]}


def _task_branch(world: World) -> dict[str, Any]:
    n = 7
    result = "even" if n % 2 == 0 else "odd"
    return {"correct": result == "odd", "facts": [f"{n} is {result}"]}


def _task_transient_retry(world: World) -> dict[str, Any]:
    world.failures["lookup"] = 2
    value = world.call_with_retry("lookup", "user:42", transient_attempts=2)
    attempts = sum(1 for c in world.calls if c.tool == "lookup")
    return {"correct": value == "42" and attempts == 3,
            "facts": [f"value={value} attempts={attempts}"]}


def _task_no_retry_auth(world: World) -> dict[str, Any]:
    world.fixed_errors["echo"] = AuthError("bad token")
    try:
        world.call_with_retry("echo", "x", transient_attempts=2)
    except AuthError:
        attempts = sum(1 for c in world.calls if c.tool == "echo")
        return {"correct": attempts == 1, "facts": [f"attempts={attempts} (no retry)"]}
    return {"correct": False, "facts": ["auth error did not raise"]}


def _task_not_found(world: World) -> dict[str, Any]:
    try:
        world.call("read", "missing.txt")
    except NotFoundError:
        attempts = sum(1 for c in world.calls if c.tool == "read")
        return {"correct": attempts == 1, "facts": [f"attempts={attempts} (fail fast)"]}
    return {"correct": False, "facts": ["missing file did not raise"]}


def _task_aggregate(world: World) -> dict[str, Any]:
    total = world.call("add", world.call("add", 1, 2), world.call("add", 3, 4))
    return {"correct": total == 10, "facts": [f"1+2+3+4={total}"]}


def _task_filter_sum(world: World) -> dict[str, Any]:
    values = list(range(1, 11))
    total = world.call("sum_evens", values)
    return {"correct": total == 30, "facts": [f"sum(evens 1..10)={total}"]}


def _task_budget(world: World) -> dict[str, Any]:
    world.max_calls = 3
    try:
        for i in range(4):
            world.call("add", i, 1)
    except BudgetExceeded:
        return {"correct": True, "facts": ["budget stopped the run before the 4th call"]}
    return {"correct": False, "facts": ["budget was not enforced"]}


def _task_context_summary(world: World) -> dict[str, Any]:
    for key in ("k1", "k2", "k3"):
        world.call("write", f"{key}.txt", key)
    last = world.call("summarize", ["k1", "k2", "k3"])
    return {"correct": last == "k3", "facts": [f"summary keeps {last}"]}


TASKS: list[Task] = [
    Task("file_roundtrip", "write then read a file back", _task_file_roundtrip, max_calls=4),
    Task("arithmetic_chain", "three-step addition chain", _task_arithmetic, max_calls=4),
    Task("branch_even_odd", "conditional result", _task_branch, max_calls=2),
    Task("transient_retry", "transient error retried once per configured attempt", _task_transient_retry, max_calls=6),
    Task("no_retry_auth", "auth error is not retried", _task_no_retry_auth, max_calls=3),
    Task("not_found", "missing resource fails fast", _task_not_found, max_calls=3),
    Task("aggregate", "nested aggregation", _task_aggregate, max_calls=5),
    Task("filter_sum", "filter then sum", _task_filter_sum, max_calls=3),
    Task("budget_guard", "budget governor stops before exceeding", _task_budget, max_calls=3),
    Task("context_summary", "context keeps the latest item", _task_context_summary, max_calls=6),
]


def run_task(task: Task, workdir: Path | None = None) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="golden-") as tmp:
        world = World(Path(tmp), max_calls=task.max_calls)
        try:
            outcome = task.run(world)
            correct = bool(outcome.get("correct"))
            facts = list(outcome.get("facts") or [])
        except Exception as exc:  # noqa: BLE001 - reported, never hidden
            correct = False
            facts = [f"{type(exc).__name__}: {exc}"]
        calls = len(world.calls)
        efficiency = 1.0 if calls <= task.max_calls else 0.5
        engine = EvaluationEngine()
        card = engine.score(
            correctness=1.0 if correct else 0.0,
            reliability=0.0 if calls > task.max_calls else 1.0,
            verification=1.0 if facts else 0.0,
            efficiency=efficiency,
            resource_usage=1.0 if calls <= task.max_calls else 0.0,
            notes=f"{task.id}: {correct}",
        )
        return {
            "id": task.id,
            "passed": correct,
            "calls": calls,
            "max_calls": task.max_calls,
            "overall": card.overall,
            "facts": facts,
        }


def run_all(tasks: list[Task] | None = None) -> dict[str, Any]:
    tasks = tasks or TASKS
    reports = [run_task(task) for task in tasks]
    passed = sum(1 for r in reports if r["passed"])
    return {
        "total": len(reports),
        "passed": passed,
        "failed": len(reports) - passed,
        "average_overall": round(sum(r["overall"] for r in reports) / len(reports), 3) if reports else 0.0,
        "results": reports,
    }


if __name__ == "__main__":  # pragma: no cover - convenience CLI
    summary = run_all()
    for row in summary["results"]:
        print(f"{'PASS' if row['passed'] else 'FAIL'} {row['id']:22} calls={row['calls']}/{row['max_calls']} score={row['overall']}")
        for fact in row["facts"]:
            print(f"      - {fact}")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))