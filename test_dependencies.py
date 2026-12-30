from dependencies import propagate_retraction
from memory import Memory
from operators import retract
from store import MemoryStore


def make(id: str, parents=()) -> Memory:
    return Memory(
        id=id, subject="user", predicate=id, value="x", claim=f"{id}.",
        parents=list(parents),
    )


def build(*memories: Memory) -> MemoryStore:
    store = MemoryStore()
    for m in memories:
        store.add(m)
    return store


def test_sole_parent_retracted_invalidates_dependent():
    m1, d1 = make("m1"), make("d1", ["m1"])
    store = build(m1, d1)
    effects = retract(store, m1)
    assert d1.retracted and not d1.flagged
    assert [(e.memory_id, e.action, e.depth) for e in effects] == [("d1", "invalidated", 1)]


def test_partial_support_is_flagged_not_invalidated():
    m1, m2, d1 = make("m1"), make("m2"), make("d1", ["m1", "m2"])
    store = build(m1, m2, d1)
    effects = retract(store, m1)
    assert d1.flagged and not d1.retracted
    assert [(e.memory_id, e.action) for e in effects] == [("d1", "flagged")]


def test_chain_propagates_with_depths():
    m1 = make("m1")
    d1, d2, d3 = make("d1", ["m1"]), make("d2", ["d1"]), make("d3", ["d2"])
    store = build(m1, d1, d2, d3)
    effects = retract(store, m1)
    assert all(m.retracted for m in (d1, d2, d3))
    assert [(e.memory_id, e.depth) for e in effects] == [("d1", 1), ("d2", 2), ("d3", 3)]


def test_flagged_memory_is_invalidated_when_last_parent_goes():
    m1, m2, d1 = make("m1"), make("m2"), make("d1", ["m1", "m2"])
    store = build(m1, m2, d1)
    retract(store, m1)
    assert d1.flagged and not d1.retracted
    retract(store, m2)
    assert d1.retracted


def test_cycle_terminates():
    r, a, b = make("r"), make("a", ["r", "b"]), make("b", ["a"])
    store = build(r, a, b)
    retract(store, r)  # must return instead of looping forever
    assert a.flagged  # still supported by b, as far as the graph can tell


def test_depth_bound_stops_the_walk():
    m1 = make("m1")
    d1, d2, d3 = make("d1", ["m1"]), make("d2", ["d1"]), make("d3", ["d2"])
    store = build(m1, d1, d2, d3)
    m1.retracted = True
    propagate_retraction(store, m1, max_depth=2)
    assert d1.retracted and d2.retracted and not d3.retracted


def test_unrelated_memories_are_untouched():
    m1, other = make("m1"), make("other")
    store = build(m1, other)
    retract(store, m1)
    assert not other.retracted and not other.flagged