"""Regression test for duplicate OpenAPI operation IDs (D-03)."""

from __future__ import annotations

from collections import Counter

from app.terminal_interface import app


def test_openapi_operation_ids_are_unique():
    schema = app.openapi()
    operation_ids = [
        operation["operationId"]
        for path in schema["paths"].values()
        for operation in path.values()
        if isinstance(operation, dict) and "operationId" in operation
    ]
    assert operation_ids, "expected a non-empty OpenAPI schema"
    duplicates = {name: count for name, count in Counter(operation_ids).items() if count > 1}
    assert duplicates == {}, f"duplicate operation IDs: {duplicates}"
