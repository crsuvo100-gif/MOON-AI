"""Tests for the disk-backed embedding cache used by the skills indexer."""

from __future__ import annotations

import gzip
import json

import pytest

from app.memory.embedding_cache import CACHE_VERSION, EmbeddingCache, text_key

def _make_cache(
    tmp_path,
    *,
    model: str = "offline",
    dim: int = 4,
    enabled: bool = False,
    chunk_size: int = 50,
):
    return EmbeddingCache(
        tmp_path / "kb_embedding_cache.gz",
        model=model,
        dim=dim,
        chunk_size=chunk_size,
        enabled=enabled,
    )


def test_roundtrip_survives_restart(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put("k1", [[0.1, 0.2, 0.3, 0.4], [1.0, 0.0, 0.0, 0.0]])
    assert len(cache) == 1
    cache.save()

    reloaded = _make_cache(tmp_path)
    assert len(reloaded) == 1
    assert reloaded.get("k1") == [[0.1, 0.2, 0.3, 0.4], [1.0, 0.0, 0.0, 0.0]]


def test_missing_file_is_empty_and_writable(tmp_path):
    cache = _make_cache(tmp_path)
    assert len(cache) == 0
    assert cache.get("nope") is None
    cache.put("k1", [[1.0, 2.0, 3.0, 4.0]])
    cache.save()
    assert (tmp_path / "kb_embedding_cache.gz").exists()


def test_meta_mismatch_discards_entries(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put("k1", [[1.0, 2.0, 3.0, 4.0]])
    cache.save()

    other = _make_cache(tmp_path, dim=8)
    assert len(other) == 0
    assert other.get("k1") is None


def test_version_mismatch_discards_entries(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put("k1", [[1.0, 2.0, 3.0, 4.0]])
    cache.save()

    path = tmp_path / "kb_embedding_cache.gz"
    data = json.loads(gzip.decompress(path.read_bytes()))
    data["meta"]["v"] = CACHE_VERSION + 1
    path.write_bytes(gzip.compress(json.dumps(data).encode()))

    other = _make_cache(tmp_path)
    assert len(other) == 0
    assert other.get("k1") is None


def test_corrupt_file_falls_back_to_empty(tmp_path):
    path = tmp_path / "kb_embedding_cache.gz"
    path.write_bytes(b"not a gzip stream")
    cache = _make_cache(tmp_path)
    assert len(cache) == 0
    # Still writable, so a later boot can rebuild it.
    cache.put("k1", [[1.0, 2.0, 3.0, 4.0]])
    cache.save()
    assert len(_make_cache(tmp_path)) == 1


def test_invalid_vectors_are_not_stored(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put("bad_dim", [[1.0, 2.0, 3.0]])  # wrong dim
    cache.put("bad_type", [[1.0, "2", 3.0, 4.0]])  # non-numeric  # pyrefly: ignore[bad-argument-type]
    cache.put("bad_empty", [])
    assert len(cache) == 0


def test_put_valid_after_corrupt_entry(tmp_path):
    path = tmp_path / "kb_embedding_cache.gz"
    path.write_bytes(b"{not json")
    cache = _make_cache(tmp_path)
    cache.put("ok", [[0.5, 0.5, 0.5, 0.5]])
    cache.save()
    reloaded = _make_cache(tmp_path)
    assert reloaded.get("ok") == [[0.5, 0.5, 0.5, 0.5]]


def test_text_key_is_stable_and_content_dependent():
    assert text_key("same text") == text_key("same text")
    assert text_key("same text") != text_key("other text")
    assert CACHE_VERSION >= 1


def test_empty_entries_do_not_overwrite_existing_file(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put("k1", [[1.0, 2.0, 3.0, 4.0]])
    cache.save()
    # Saving an empty cache must not delete a good one.
    empty = _make_cache(tmp_path)
    empty.save()
    assert len(_make_cache(tmp_path)) == 1


@pytest.mark.parametrize("bad", [[], [[1.0, 2.0]], "x", 3])
def test_put_ignores_malformed_vectors(tmp_path, bad: object) -> None:
    cache = _make_cache(tmp_path)
    cache.put("k", bad)  # type: ignore[arg-type]
    assert len(cache) == 0
