"""skills_library.py -- index the bundled Hermes skill corpus into MOON-AI's KB.

The corpus under skills/ (copied from the environment backup) contains 100+
Hermes SKILL.md instruction sets. Indexing them makes that know-how
retrievable via MOON-AI's semantic recall, so the skills are functionally
available to her (not just dead files on disk).
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from app.memory.embedding_cache import EmbeddingCache, text_key
from app.utils.text import chunk_text

logger = logging.getLogger(__name__)

SKILLS_DIR = Path(__file__).resolve().parent.parent.parent / "skills"


async def index_skills(
    knowledge_base,
    cache: EmbeddingCache | None = None,
) -> int:
    """Index every SKILL.md in the corpus. Returns number indexed.

    When a cache is supplied, documents whose text already has vectors are
    rebuilt from them instead of re-embedding; that turns warm boots from a
    ~15s embedding pass into a couple of seconds of in-memory indexing. Misses
    and meta changes fall back to embedding, and any failure here is non-fatal
    for the boot (the caller logs "skills index skipped").
    """
    if not SKILLS_DIR.exists():
        logger.info("skills/ dir absent; skipping skills index")
        return 0
    count = 0
    t0 = time.perf_counter()
    for skill_md in sorted(SKILLS_DIR.glob("*/SKILL.md")) + sorted(SKILLS_DIR.glob("*/*/SKILL.md")):
        try:
            text = skill_md.read_text(errors="replace")
            rel = skill_md.relative_to(SKILLS_DIR)
            doc_id = f"skill_{rel}".replace("/", "_").replace(".md", "")
            chunks = chunk_text(text, max_chars=knowledge_base.chunk_size)
            key = text_key(text)
            vectors = cache.get(key) if cache is not None else None
            if vectors is None or len(vectors) != len(chunks):
                vectors = await knowledge_base.embeddings.embed_many(chunks)
                if cache is not None:
                    # embed_many can report numeric/string elements; the cache
                    # only accepts floats, so normalise before storing.
                    cache.put(key, [[float(x) for x in vec] for vec in vectors])
            await knowledge_base.index_document_prepared(doc_id, chunks, vectors)
            count += 1
        except Exception as exc:  # noqa: BLE001
            logger.debug("skill index skip %s: %s", skill_md, exc)
    if cache is not None:
        cache.save()
    elapsed = time.perf_counter() - t0
    logger.info(
        "Indexed %d skills into knowledge base in %.2fs", count, elapsed
    )
    return count
