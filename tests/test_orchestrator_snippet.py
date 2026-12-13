"""Regression tests for python_executor snippet extraction.

Bug: a fenced block was passed through verbatim, so the executor received
```python markers and raised SyntaxError. Plain print/exec matches must still
work, and prose without a snippet must return None.
"""

from app.brain.orchestrator import _snippet_args


def test_fenced_python_block_strips_markers() -> None:
    prompt = "Run this:\n```python\nprint(6 * 7)\n```\n"
    assert _snippet_args(prompt) == {"code": "print(6 * 7)"}


def test_fenced_block_without_language_tag() -> None:
    prompt = "```\nx = 2\nprint(x)\n```"
    assert _snippet_args(prompt) == {"code": "x = 2\nprint(x)"}


def test_plain_print_expression_still_works() -> None:
    assert _snippet_args("print(6 * 7)") == {"code": "print(6 * 7)"}


def test_exec_statement_still_works() -> None:
    # print/exec are passed as full statements so output still happens.
    assert _snippet_args("exec(1 + 1)") == {"code": "exec(1 + 1)"}


def test_prose_without_snippet_returns_none() -> None:
    assert _snippet_args("explain what a list is") is None