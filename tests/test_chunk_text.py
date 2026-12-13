"""Regression: chunk_text must not duplicate text and must pack to max_chars."""

from __future__ import annotations

from app.utils.text import chunk_text


def test_no_duplication_for_repeated_lines() -> None:
    text = "alpha beta gamma\n" * 100
    chunks = chunk_text(text, max_chars=1500)
    # ~1700 chars -> 2 chunks, not 25 copies of a full buffer.
    assert len(chunks) <= 3
    total = sum(len(c) for c in chunks)
    assert 1600 <= total <= 1750
    assert len(set(chunks)) == len(chunks)


def test_respects_max_chars_and_covers_text() -> None:
    text = "\n".join(f"line number {i} with some words in it" for i in range(500))
    chunks = chunk_text(text, max_chars=400)
    assert all(len(c) <= 400 for c in chunks)
    joined = "\n".join(chunks)
    assert joined.replace("\n", "") == text.replace("\n", "")


def test_long_paragraph_is_hard_split() -> None:
    text = "x" * 3000 + "\n" + "tail"
    chunks = chunk_text(text, max_chars=1000)
    assert all(len(c) <= 1000 for c in chunks)
    assert "".join(chunks).startswith("x" * 3000)
    assert chunks[-1] == "tail"


def test_real_skill_file_is_not_exploded() -> None:
    from pathlib import Path

    skill = sorted(Path("skills").glob("*/SKILL.md"))[0]
    text = skill.read_text(errors="replace")
    chunks = chunk_text(text, max_chars=1500)
    # ~14KB file should not produce hundreds of chunks from one buffer.
    assert len(chunks) <= 40
    assert sum(len(c) for c in chunks) <= len(text) * 1.05
