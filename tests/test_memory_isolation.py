"""R-07: memory isolation between agents.

Two properties are deliberately separated here, because they fail differently:

1. Hard isolation -- two distinct store backends must never see each other's
   rows, not even through a query that does not filter by agent.
2. Shared-backend isolation -- the default memory store is a process-wide
   singleton (``memory_store_factory``), so every manager built without an
   explicit store shares one database. In that configuration the agent filter
   is the only thing preventing bleed, and it must hold in both directions.
"""

import uuid

import pytest

from app.memory.cognitive import CognitiveMemoryManager
from app.memory.record import MemoryType, Scope
from app.memory.store import LocalMemoryStore


def _marker(tag: str) -> str:
    return f"isolation-{tag}-{uuid.uuid4().hex}"


@pytest.fixture()
def pair(tmp_path):
    """Two managers with genuinely separate store backends."""
    store_a = LocalMemoryStore(db_path=tmp_path / "agent-a.db")
    store_b = LocalMemoryStore(db_path=tmp_path / "agent-b.db")
    return CognitiveMemoryManager(store=store_a, agent_id="agent-a"), \
        CognitiveMemoryManager(store=store_b, agent_id="agent-b"), store_a, store_b


def test_two_separate_stores_do_not_bleed(pair):
    mgr_a, mgr_b, store_a, store_b = pair
    only_a = _marker("only-a")
    only_b = _marker("only-b")

    mgr_a.store(only_a, scope=Scope.AGENT, agent_id="agent-a", type_=MemoryType.USER, explicit=True)
    mgr_b.store(only_b, scope=Scope.AGENT, agent_id="agent-b", type_=MemoryType.USER, explicit=True)

    # Each agent sees its own record.
    assert any(r.record.content == only_a for r in mgr_a.search(only_a, top_k=5, agent_id="agent-a"))
    assert any(r.record.content == only_b for r in mgr_b.search(only_b, top_k=5, agent_id="agent-b"))

    # ...and neither sees the other's, even when the query is a poor match
    # (search returns the caller's ranked memories, so assert on content, not emptiness).
    assert only_a not in {r.record.content for r in mgr_b.search(only_a, top_k=50, agent_id="agent-b")}
    assert only_b not in {r.record.content for r in mgr_a.search(only_b, top_k=50, agent_id="agent-a")}

    # Stronger: the other agent's backend holds no row for this payload at all,
    # so the isolation is at the storage layer rather than in a query predicate.
    assert only_a not in {r.content for r in store_b.query(limit=1000)}
    assert only_b not in {r.content for r in store_a.query(limit=1000)}


def test_explicit_store_does_not_touch_the_default_singleton(tmp_path, monkeypatch):
    """A manager given an explicit store must not fall back to the cached one."""
    poisoned_store = LocalMemoryStore(db_path=tmp_path / "poisoned.db")
    CognitiveMemoryManager(store=poisoned_store, agent_id="default-agent").store(
        "default-singleton-marker", scope=Scope.AGENT, agent_id="default-agent",
        type_=MemoryType.USER, explicit=True)

    monkeypatch.setattr("app.memory.cognitive.memory_store_factory", lambda: poisoned_store)

    own = LocalMemoryStore(db_path=tmp_path / "own.db")
    mgr = CognitiveMemoryManager(store=own, agent_id="own-agent")

    marker = _marker("own")
    mgr.store(marker, scope=Scope.AGENT, agent_id="own-agent",
              type_=MemoryType.USER, explicit=True)

    assert any(r.record.content == marker for r in mgr.search(marker, top_k=5, agent_id="own-agent"))
    # The poisoned backend is not reachable through this manager.
    assert mgr.search("default-singleton-marker", top_k=50, agent_id="own-agent") == []
    assert "default-singleton-marker" not in {r.content for r in own.query(limit=1000)}


def test_shared_backend_still_filters_by_agent(tmp_path):
    """One database, two agents: isolation must come from the filter, not luck."""
    store = LocalMemoryStore(db_path=tmp_path / "shared.db")
    mgr_a = CognitiveMemoryManager(store=store, agent_id="agent-a")
    mgr_b = CognitiveMemoryManager(store=store, agent_id="agent-b")

    only_a = _marker("shared-a")
    only_b = _marker("shared-b")
    mgr_a.store(only_a, scope=Scope.AGENT, agent_id="agent-a",
                type_=MemoryType.USER, explicit=True)
    mgr_b.store(only_b, scope=Scope.AGENT, agent_id="agent-b",
                type_=MemoryType.USER, explicit=True)

    assert only_a not in {r.record.content for r in mgr_b.search(only_b, top_k=50, agent_id="agent-b")}
    assert only_b not in {r.record.content for r in mgr_a.search(only_a, top_k=50, agent_id="agent-a")}

    # The rows exist -- so this is filtering, not missing data.
    assert len(store.query(scope=Scope.AGENT, agent_id="agent-a")) >= 1
    assert len(store.query(scope=Scope.AGENT, agent_id="agent-b")) >= 1