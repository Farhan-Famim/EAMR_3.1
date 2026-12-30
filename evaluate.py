import importlib
import sys

import copy
from dataclasses import replace

from memory import Memory
from store import MemoryStore
from operators import supersede, refine, split, retract, defer
from read import recall
from bench import Observation, Query
from scenarios import SCENARIOS


def flatten(m: Memory) -> Memory:
    """What an overwrite-style store sees: no conditions, no scopes."""
    return replace(m, conditions={}, scope="global")


def oracle(store: MemoryStore, o: Observation) -> None:
    """Apply the gold (correct) operator for this observation."""
    target = store.get(o.target) if o.target else None
    if o.gold_op in ("add", "derive"):
        store.add(o.memory)
    elif o.gold_op == "supersede":
        supersede(store, target, o.memory)
    elif o.gold_op == "refine":
        refine(store, target, o.memory)
    elif o.gold_op == "split":
        split(store, target, o.memory, old_scope=o.old_scope)
    elif o.gold_op == "retract":
        retract(store, target)
    elif o.gold_op == "defer":
        defer(store, o.memory)


def always_latest(store: MemoryStore, o: Observation) -> None:
    """Every conflict is treated as an update: the newest fact wins."""
    if o.memory is None:
        return  # this kind of store cannot express a retraction
    new = flatten(o.memory)
    conflicts = store.find_conflicts(new)
    if conflicts:
        supersede(store, conflicts[0], new)
    else:
        store.add(new)


def always_default(store: MemoryStore, o: Observation) -> None:
    """The first fact is kept; anything that conflicts with it is ignored."""
    if o.memory is None:
        return
    new = flatten(o.memory)
    if not store.find_conflicts(new):
        store.add(new)


def run(scenario, apply_obs) -> MemoryStore:
    """Feed a scenario's observations to a system, one by one."""
    store = MemoryStore()
    for o in copy.deepcopy(scenario.observations):
        apply_obs(store, o)
    return store


def answer(store: MemoryStore, q: Query) -> str | None:
    m = recall(store, q.subject, q.predicate,
               context=q.context, scope=q.scope, t=q.t)
    return m.value if m else None


def scenario_results(scenario, apply_obs) -> list[bool]:
    """One True/False per query: did the system give the expected answer?"""
    store = run(scenario, apply_obs)
    return [answer(store, q) == q.expected for q in scenario.queries]


SYSTEMS = {
    "oracle": oracle,
    "always_latest": always_latest,
    "always_default": always_default,
}

if __name__ == "__main__":
    if len(sys.argv) == 3:
        SCENARIOS = getattr(importlib.import_module(sys.argv[1]), sys.argv[2])
    results = {
        name: [scenario_results(s, fn) for s in SCENARIOS]
        for name, fn in SYSTEMS.items()
    }
    names = list(SYSTEMS)
    print(f"{'scenario':<10}{'type':<14}" + "".join(f"{n:<16}" for n in names))
    for i, s in enumerate(SCENARIOS):
        cells = "".join(
            f"{'PASS' if all(results[n][i]) else 'FAIL':<16}" for n in names
        )
        print(f"{s.id:<10}{s.conflict_type:<14}{cells}")

    total_q = sum(len(s.queries) for s in SCENARIOS)
    print()
    print("Queries correct: " + ", ".join(
        f"{n} {sum(sum(r) for r in results[n])}/{total_q}" for n in names))
    print("Scenarios passed: " + ", ".join(
        f"{n} {sum(all(r) for r in results[n])}/{len(SCENARIOS)}" for n in names))

    print()
    for role in ("default", "exception"):
        parts = []
        for n in names:
            hits = [
                ok
                for s, flags in zip(SCENARIOS, results[n])
                for q, ok in zip(s.queries, flags)
                if q.role == role
            ]
            parts.append(f"{n} {sum(hits)}/{len(hits)}")
        print(f"{role.capitalize()} accuracy: " + ", ".join(parts))