"""Golden-task regression suite (evaluation area 7.01)."""

from __future__ import annotations

import pytest

from app.evaluation.golden import TASKS, run_all, run_task


@pytest.mark.parametrize("task", TASKS, ids=[t.id for t in TASKS])
def test_golden_task(task) -> None:
    report = run_task(task)
    assert report["passed"], f"{task.id} failed: {report['facts']}"


def test_all_ten_golden_tasks_pass() -> None:
    summary = run_all()
    assert summary["total"] == 10
    assert summary["failed"] == 0, summary["results"]
    assert summary["average_overall"] >= 0.9


def test_task_ids_are_unique() -> None:
    ids = [t.id for t in TASKS]
    assert len(ids) == len(set(ids))