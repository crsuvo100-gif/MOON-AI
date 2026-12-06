"""Regression tests for the data_export tool (csv/json/excel)."""

import pytest
from openpyxl import load_workbook

from agent.engine import _tool_data_export


def _cell_matrix(path):
    wb = load_workbook(path)
    assert wb is not None
    ws = wb.active
    assert ws is not None
    return [["" if c.value is None else c.value for c in row] for row in ws.iter_rows()]


@pytest.mark.asyncio
async def test_data_export_excel_aligns_heterogeneous_rows(tmp_path):
    """Rows with different key orders/keys must not shift into wrong columns."""
    out = tmp_path / "rows.xlsx"
    result = await _tool_data_export(
        {
            "action": "excel",
            "output": str(out),
            "sheet_name": "Data",
            "data": [
                {"a": 1, "b": 2},
                {"b": 3, "c": 4},
            ],
        }
    )
    assert "error" not in result, result
    assert result["rows"] == 2
    assert _cell_matrix(out) == [
        ["a", "b", "c"],
        [1, 2, ""],
        ["", 3, 4],
    ]


@pytest.mark.asyncio
async def test_data_export_excel_same_keys_unchanged(tmp_path):
    out = tmp_path / "same.xlsx"
    result = await _tool_data_export(
        {"action": "excel", "output": str(out), "data": [{"a": 1, "b": 2}, {"a": 3, "b": 4}]}
    )
    assert "error" not in result, result
    assert _cell_matrix(out) == [
        ["a", "b"],
        [1, 2],
        [3, 4],
    ]