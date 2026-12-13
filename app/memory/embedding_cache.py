"""embedding_cache.py -- disk cache of chunk embeddings for the bundled skill corpus.

The knowledge base is in-memory (``InMemoryVectorStore``) and rebuilt on every
boot, so re-embedding the skill corpus costs ~15s of the ~19s startup. This
cache stores one vector set per document text (keyed by sha256 of the text) and
is invalidated wholesale when any embedding/chunking input changes:

    CACHE_VERSION | model | dim | enabled | chunk_size

Fail-open by design: any read, parse, or write problem disables the cache and
the caller falls back to embedding everything. The cache never affects
correctness of retrieval, only how much work the boot repeats.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Bump when the on-disk layout or the chunking logic changes.
CACHE_VERSION = 1


def text_key(text: str) -> str:
    """Stable key for a document's text (meta handles model/chunking inputs)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class EmbeddingCache:
    def __init__(
        self,
        path: str | Path,
        *,
        model: str,
        dim: int,
        chunk_size: int,
        enabled: bool,
    ) -> None:
        self.path = Path(path)
        self.meta = {
            "v": CACHE_VERSION,
            "model": model,
            "dim": dim,
            "enabled": enabled,
            "chunk_size": chunk_size,
        }
        self._entries: dict[str, list[list[float]]] = {}
        self._load()

    def _valid(self, vectors: Any) -> bool:
        if not isinstance(vectors, list) or not vectors:
            return False
        dim = self.meta["dim"]
        return all(
            isinstance(vec, list)
            and len(vec) == dim
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in vec)
            for vec in vectors
        )

    def _load(self) -> None:
        try:
            if not self.path.exists():
                return
            raw = gzip.decompress(self.path.read_bytes())
            data = json.loads(raw)
            if data.get("meta") != self.meta:
                logger.info("embedding cache meta mismatch; ignoring entries")
                self._entries = {}
                return
            entries = data.get("entries")
            if not isinstance(entries, dict):
                self._entries = {}
                return
            loaded = 0
            for key, vectors in entries.items():
                if self._valid(vectors):
                    self._entries[str(key)] = vectors  # type: ignore[assignment]
                    loaded += 1
            logger.info("embedding cache loaded %d entries from %s", loaded, self.path)
        except Exception as exc:  # noqa: BLE001
            logger.warning("embedding cache unreadable (%s); disabling", exc)
            self._entries = {}

    def get(self, key: str) -> list[list[float]] | None:
        return self._entries.get(key)

    def put(self, key: str, vectors: list[list[float]]) -> None:
        if self._valid(vectors):
            self._entries[key] = vectors

    def save(self) -> None:
        if not self._entries:
            return
        tmp = self.path.with_name(self.path.name + ".tmp")
        payload = {"meta": self.meta, "entries": self._entries}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(tmp, "wt", encoding="utf-8") as fh:
                json.dump(payload, fh, separators=(",", ":"))
            os.replace(tmp, self.path)
        except Exception as exc:  # noqa: BLE001
            logger.warning("embedding cache write failed (%s)", exc)

    def __len__(self) -> int:
        return len(self._entries)
