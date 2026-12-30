from memory import Memory
from store import MemoryStore
from operators import supersede, refine, split, retract, defer


def show(store: MemoryStore) -> None:
    """Print every memory in a readable one-line form."""
    for m in store.memories.values():
        end = "now" if m.valid_until is None else m.valid_until
        cond = m.conditions if m.conditions else "-"
        flag = " RETRACTED" if m.retracted else ""
        print(
            f"  {m.id}: {m.subject}.{m.predicate} = {m.value} | "
            f"scope={m.scope} | if={cond} | valid [{m.valid_from}, {end}){flag}"
        )
    for m in store.working:
        print(f"  (working) {m.subject}.{m.predicate} = {m.value}")


def only_conflict(store: MemoryStore, new: Memory) -> Memory:
    """Find the one existing memory that `new` conflicts with."""
    found = store.find_conflicts(new)
    assert len(found) == 1, f"expected 1 conflict, found {len(found)}"
    return found[0]


store = MemoryStore()

# Sessions 1-4: new facts, no conflicts, so they are simply added
store.add(Memory(
    id="m1", subject="user", predicate="deploys_on", value="Kubernetes",
    claim="We deploy everything on Kubernetes.", valid_from=1, recorded_at=1,
))
store.add(Memory(
    id="m2", subject="VisionX", predicate="framework", value="PyTorch",
    claim="VisionX uses PyTorch.", valid_from=2, recorded_at=2,
))
store.add(Memory(
    id="m3", subject="user", predicate="uses_database", value="MySQL",
    claim="I use MySQL.", valid_from=3, recorded_at=3,
))
store.add(Memory(
    id="m4", subject="user", predicate="editor", value="Vim",
    claim="I use Vim.", valid_from=4, recorded_at=4,
))

# Session 5: "For this quick experiment, just use Docker." -> REFINE
new = Memory(
    id="m5", subject="user", predicate="deploys_on", value="Docker",
    claim="For this quick experiment, just use Docker.",
    conditions={"task_type": "experiment"}, valid_from=5, recorded_at=5,
)
refine(store, only_conflict(store, new), new)

# Session 6: "We moved VisionX to JAX." -> SUPERSEDE
new = Memory(
    id="m6", subject="VisionX", predicate="framework", value="JAX",
    claim="We moved VisionX to JAX.", valid_from=6, recorded_at=6,
)
supersede(store, only_conflict(store, new), new)

# Session 7: "Project B uses Postgres." -> SPLIT
new = Memory(
    id="m7", subject="user", predicate="uses_database", value="Postgres",
    claim="Project B uses Postgres.", scope="project:B",
    valid_from=7, recorded_at=7,
)
split(store, only_conflict(store, new), new, old_scope="project:A")

# Session 8: "Actually, I never used Vim." -> RETRACT
retract(store, store.get("m4"))

# Session 9: "I am on my laptop today, so no GPU." -> DEFER
defer(store, Memory(
    id="m8", subject="user", predicate="has_gpu", value="no",
    claim="I am on my laptop today, so no GPU.", valid_from=9, recorded_at=9,
))

if __name__ == "__main__":
    print("Final memory state:")
    show(store)