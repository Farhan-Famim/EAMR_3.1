from dataclasses import dataclass, field
from memory import Memory
from store import MemoryStore


def is_applicable(m: Memory, context: dict[str, str], scope: str, t: int) -> bool:
    """Can this rule answer a query with this context, scope and time?"""
    if not m.is_valid_at(t):
        return False
    if m.scope != "global" and m.scope != scope:
        return False
    return all(context.get(key) == value for key, value in m.conditions.items())


def more_specific(a: Memory, b: Memory) -> bool:
    """True if rule `a` has all of b's conditions plus at least one more."""
    return a.conditions.items() > b.conditions.items()


def recall(
    store: MemoryStore,
    subject: str,
    predicate: str,
    context: dict[str, str] | None = None,
    scope: str = "global",
    t: int = 0,
) -> Memory | None:
    """Pick the rule that applies to this query, or None if nothing does."""
    context = context or {}
    applicable = [
        m
        for m in store.memories.values()
        if m.subject == subject
        and m.predicate == predicate
        and is_applicable(m, context, scope, t)
    ]
    # Keep only rules that no other applicable rule is more specific than
    best = [
        m for m in applicable if not any(more_specific(o, m) for o in applicable)
    ]
    if not best:
        return None
    # Remaining ties: newest valid time wins, then newest recorded time
    return max(best, key=lambda m: (m.valid_from, m.recorded_at))

@dataclass
class RecallResult:
    answer: Memory | None
    ambiguities: list[Memory] = field(default_factory=list)


def is_undetermined(m: Memory, context: dict[str, str], scope: str, t: int) -> bool:
    """Valid and in scope, but the query doesn't say enough to know if its
    conditions hold (and nothing in the query contradicts them)."""
    if not m.is_valid_at(t):
        return False
    if m.scope != "global" and m.scope != scope:
        return False
    missing = [k for k in m.conditions if k not in context]
    contradicted = any(
        k in context and context[k] != v for k, v in m.conditions.items()
    )
    return bool(missing) and not contradicted


def recall_with_notes(
    store: MemoryStore,
    subject: str,
    predicate: str,
    context: dict[str, str] | None = None,
    scope: str = "global",
    t: int = 0,
) -> RecallResult:
    """Like `recall`, but also lists rules we can't rule in or out."""
    context = context or {}
    answer = recall(store, subject, predicate, context, scope, t)
    ambiguities = [
        m
        for m in store.memories.values()
        if m.subject == subject
        and m.predicate == predicate
        and is_undetermined(m, context, scope, t)
    ]
    return RecallResult(answer, ambiguities)