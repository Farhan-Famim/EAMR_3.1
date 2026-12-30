from memory import Memory
from store import MemoryStore
from dependencies import propagate_retraction

def supersede(store: MemoryStore, old: Memory, new: Memory) -> None:
    """The world changed: close the old fact's valid interval, add the new one."""
    if new.valid_from < old.valid_from:
        raise ValueError("A superseding memory cannot start before the old one")
    old.valid_until = new.valid_from
    store.add(new)


def refine(store: MemoryStore, old: Memory, new: Memory) -> None:
    """Keep the old default untouched and add a conditional exception."""
    if not old.conditions.items() < new.conditions.items():
        raise ValueError(
            "An exception must be narrower than the old rule "
            "(it needs strictly more conditions)"
        )
    store.add(new)


def split(
    store: MemoryStore, old: Memory, new: Memory, old_scope: str | None = None
) -> None:
    """Both facts are true, but about different things (projects, people, ...)."""
    if old_scope is not None:
        old.scope = old_scope
    if old.scope == new.scope:
        raise ValueError("SPLIT needs the two memories to end up in different scopes")
    store.add(new)


def retract(store: MemoryStore, target: Memory):
    """The old statement was never true: flag it so it never counts again,
    then update the memories that were derived from it."""
    target.retracted = True
    return propagate_retraction(store, target)

def defer(store: MemoryStore, new: Memory) -> None:
    """A temporary state: keep it only for this session, not long-term."""
    store.working.append(new)


if __name__ == "__main__":
    # SUPERSEDE: "We moved VisionX to JAX."
    store = MemoryStore()
    pytorch = Memory(
        id="m1", subject="VisionX", predicate="framework", value="PyTorch",
        claim="VisionX uses PyTorch.", valid_from=1, recorded_at=1,
    )
    jax = Memory(
        id="m2", subject="VisionX", predicate="framework", value="JAX",
        claim="We moved VisionX to JAX.", valid_from=6, recorded_at=6,
    )
    store.add(pytorch)
    supersede(store, pytorch, jax)
    print("SUPERSEDE")
    print("PyTorch valid at t=3:", pytorch.is_valid_at(3))
    print("PyTorch valid at t=7:", pytorch.is_valid_at(7))
    print("JAX valid at t=7:", jax.is_valid_at(7))

    # REFINE: Kubernetes default + Docker exception
    store = MemoryStore()
    k8s = Memory(
        id="m1", subject="user", predicate="deploys_on", value="Kubernetes",
        claim="We deploy everything on Kubernetes.", valid_from=1, recorded_at=1,
    )
    docker = Memory(
        id="m2", subject="user", predicate="deploys_on", value="Docker",
        claim="For this quick experiment, just use Docker.",
        conditions={"task_type": "experiment"}, valid_from=5, recorded_at=5,
    )
    store.add(k8s)
    refine(store, k8s, docker)
    print("REFINE")
    print("Kubernetes valid_until:", k8s.valid_until)
    print("Docker conditions:", docker.conditions)
    print("Memories in store:", len(store.memories))