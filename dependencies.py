from collections import deque
from dataclasses import dataclass

from memory import Memory
from store import MemoryStore


@dataclass
class Effect:
    memory_id: str
    action: str   # "invalidated" or "flagged"
    depth: int    # 1 = derived directly from the retracted memory


def is_active(store: MemoryStore, memory_id: str) -> bool:
    """A parent supports its dependents while it exists and is not retracted."""
    m = store.memories.get(memory_id)
    return m is not None and not m.retracted


def propagate_retraction(
    store: MemoryStore, retracted: Memory, max_depth: int = 10
) -> list[Effect]:
    """Walk the dependency graph from a retracted memory and update what was
    derived from it. Memories with no remaining support are invalidated; those
    with some support left are flagged for re-derivation."""
    effects: dict[str, Effect] = {}
    queue = deque([(retracted.id, 0)])
    while queue:
        current, depth = queue.popleft()
        if depth >= max_depth:
            continue
        for m in list(store.memories.values()):
            if current not in m.parents or m.retracted:
                continue
            remaining = [p for p in m.parents if is_active(store, p)]
            if remaining:
                m.flagged = True
                effects[m.id] = Effect(m.id, "flagged", depth + 1)
            else:
                m.retracted = True
                effects[m.id] = Effect(m.id, "invalidated", depth + 1)
                queue.append((m.id, depth + 1))  # whatever depends on it, too
    return list(effects.values())