"""Tests for the skills indexer's embedding cache path."""

from __future__ import annotations

from collections.abc import Mapping

import pytest

from app.knowledge import skills_library
from app.memory.embedding_cache import EmbeddingCache
from app.utils.text import chunk_text


class FakeEmbeddings:
    """Deterministic embedding stub that records how often it is called."""

    def __init__(self, dim: int = 4):
        self.dim = dim
        self.calls: list[list[str]] = []

    async def embed_many(self, texts):
        self.calls.append(list(texts))
        return [[float(len(t) % 7), float(i), 0.0, 1.0] for i, t in enumerate(texts)]


class FakeKB:
    def __init__(self, dim: int = 4):
        self.chunk_size = 50
        self.embeddings = FakeEmbeddings(dim)
        self.docs: dict[str, list[str]] = {}

    async def index_document_prepared(self, doc_id, chunks, vectors, metadata=None, tags=None):
        assert len(chunks) == len(vectors)
        self.docs[doc_id] = list(chunks)
        return len(chunks)


def _write_skills(root, texts: Mapping[str, str]) -> None:
    for rel, text in texts.items():
        path = root / rel / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def _new_cache(path, *, dim: int = 4, chunk_size: int = 50):
    return EmbeddingCache(
        path, model="offline", dim=dim, enabled=False, chunk_size=chunk_size
    )


async def _index(root, kb, cache=None, chunk_size: int = 50):
    old = kb.chunk_size
    kb.chunk_size = chunk_size
    try:
        return await skills_library.index_skills(kb, cache=cache)
    finally:
        kb.chunk_size = old


@pytest.fixture()
def skills_root(tmp_path, monkeypatch):
    root = tmp_path / "skills"
    root.mkdir()
    monkeypatch.setattr(skills_library, "SKILLS_DIR", root)
    return root


async def test_cache_rebuilds_without_reembedding(skills_root, tmp_path):
    texts = {"a": "alpha " * 100, "a/b": "beta " * 100}
    _write_skills(skills_root, texts)
    path = tmp_path / "kb_embedding_cache.gz"

    kb1 = FakeKB()
    count1 = await _index(skills_root, kb1, cache=_new_cache(path))
    assert count1 == 2
    assert len(kb1.embeddings.calls) == 2  # one embed per distinct doc

    kb2 = FakeKB()
    count2 = await _index(skills_root, kb2, cache=_new_cache(path))
    assert count2 == 2
    assert kb2.embeddings.calls == []  # warm boot: zero embeddings
    assert kb2.docs == kb1.docs


async def test_changed_document_is_reembedded_only(skills_root, tmp_path):
    texts = {"a": "alpha " * 100, "a/b": "beta " * 100}
    _write_skills(skills_root, texts)
    path = tmp_path / "kb_embedding_cache.gz"

    await _index(skills_root, FakeKB(), cache=_new_cache(path))

    changed = "gamma " * 100
    (skills_root / "a" / "SKILL.md").write_text(changed)

    kb = FakeKB()
    await _index(skills_root, kb, cache=_new_cache(path))
    expected = len(chunk_text(changed, max_chars=kb.chunk_size))
    assert len(kb.embeddings.calls) == 1
    assert len(kb.embeddings.calls[0]) == expected
    assert kb.docs["skill_a_SKILL"] == chunk_text(changed, max_chars=50)
    assert kb.docs["skill_a_b_SKILL"] == chunk_text(texts["a/b"], max_chars=50)


async def test_chunk_size_change_invalidates_all(skills_root, tmp_path):
    _write_skills(skills_root, {"a": "alpha " * 100, "a/b": "beta " * 100})
    path = tmp_path / "kb_embedding_cache.gz"
    await _index(skills_root, FakeKB(), cache=_new_cache(path))

    kb = FakeKB()
    await _index(skills_root, kb, cache=_new_cache(path), chunk_size=30)
    assert len(kb.embeddings.calls) == 2  # meta mismatch: re-embed everything
    assert kb.docs["skill_a_SKILL"] != chunk_text("alpha " * 100, max_chars=50)


async def test_dim_change_invalidates_all(skills_root, tmp_path):
    _write_skills(skills_root, {"a": "alpha " * 100})
    path = tmp_path / "kb_embedding_cache.gz"
    await _index(skills_root, FakeKB(), cache=_new_cache(path))

    kb = FakeKB(dim=8)
    await _index(skills_root, kb, cache=_new_cache(path, dim=8))
    assert len(kb.embeddings.calls) == 1


async def test_missing_corpus_returns_zero(skills_root, tmp_path, monkeypatch):
    monkeypatch.setattr(skills_library, "SKILLS_DIR", tmp_path / "nope")
    kb = FakeKB()
    assert await _index(skills_root, kb) == 0
    assert kb.docs == {}


async def test_broken_cache_file_still_indexes(skills_root, tmp_path):
    _write_skills(skills_root, {"a": "alpha " * 100})
    path = tmp_path / "kb_embedding_cache.gz"
    path.write_bytes(b"not gzip")

    kb = FakeKB()
    count = await _index(skills_root, kb, cache=_new_cache(path))
    assert count == 1
    assert len(kb.embeddings.calls) == 1
    # The rebuilt cache is usable by the next boot.
    kb2 = FakeKB()
    await _index(skills_root, kb2, cache=_new_cache(path))
    assert kb2.embeddings.calls == []
    assert kb2.docs == kb.docs
