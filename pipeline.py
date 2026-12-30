from dataclasses import dataclass

from memory import Memory
from store import MemoryStore
from operators import supersede, refine, split, retract, defer
from judge import different_entity, is_exception, is_retraction, is_transient


def norm(text: str) -> str:
    return text.strip().lower().replace("_", " ")


@dataclass
class Decision:
    op: str                      # add, supersede, refine, split, retract, defer or noop
    target: str | None = None    # id of the existing memory it revises
    old_scope: str | None = None  # for split: scope to give the existing memory
    new_scope: str | None = None  # for split: scope to give the new memory
    new_conditions: dict | None = None  # for supersede: conditions to give the new memory

def claim_to_memory(claim: dict, id: str, t: int, text: str) -> Memory:
    """Turn an extracted claim into a Memory that starts at time t."""
    return Memory(
        id=id,
        subject=claim["subject"],
        predicate=claim["predicate"],
        value=claim["value"],
        claim=text,
        conditions={
            norm(k).replace(" ", "_"): norm(v) for k, v in claim["conditions"].items()
        },
        scope=claim["scope"],
        valid_from=t,
        recorded_at=t,
        evidence=[f"Session {t}: {text}"],
    )


def known_claims(store: MemoryStore, t: int) -> list[dict]:
    """Existing memories, in the form the extraction prompt expects."""
    return [
        {
            "subject": m.subject, "predicate": m.predicate, "value": m.value,
            "conditions": m.conditions, "scope": m.scope,
        }
        for m in store.memories.values()
        if m.is_valid_at(t)
    ]


def pick_retraction_target(
    candidates: list[Memory], new: Memory
) -> Memory | None:
    """
    Find an existing memory whose value matches the statement
    being taken back.

    If no value matches, reject the retraction and allow
    the remaining decision checks to continue.
    """
    new_value = norm(new.value)

    if not new_value:
        return None

    matching = [
        m for m in candidates
        if norm(m.value) == new_value
    ]

    if not matching:
        return None

    return max(matching, key=lambda m: m.recorded_at)


def decide(store: MemoryStore, new: Memory, text: str) -> Decision:
    """Choose the operator for a new memory, following the paper's write path."""
    t = new.valid_from
    candidates = [
        m for m in store.memories.values()
        if norm(m.subject) == norm(new.subject)
        and norm(m.predicate) == norm(new.predicate)
        and m.is_valid_at(t)
    ]
    if not candidates:
        return Decision("add")

    # 1. Scope check (code)
    same_scope = [m for m in candidates if norm(m.scope) == norm(new.scope)]
    if not same_scope:
        return Decision("split", candidates[0].id)
    latest = max(same_scope, key=lambda m: m.recorded_at)

    # 2. Retraction check (model). This runs before the transient check on purpose:
    #    a correction ("ignore that, I never ...") must not be mistaken for a
    #    passing remark.
    if is_retraction(latest.claim, text):
        target = pick_retraction_target(same_scope, new)

        if target is not None:
            return Decision("retract", target.id)

        # Value mismatch: possible false-positive retraction.
        # Continue with the remaining decision checks.

    # 3. Transient check (model)
    if is_transient(text):
        return Decision("defer")

    # 4. Condition check: a narrower condition than an existing rule?
    narrower = [m for m in same_scope if m.conditions.items() < new.conditions.items()]
    if narrower:
        best = max(narrower, key=lambda m: len(m.conditions))
        if is_exception(best.claim, text):  # model: only in that situation?
            return Decision("refine", best.id)
        # a general change with a reason attached ("... because ..."): replace it
        return Decision("supersede", best.id, new_conditions=dict(best.conditions))

    # 5. Fallback: replace the rule with the same conditions, unless the two
    #    statements turn out to be about different things
    same_conditions = [m for m in same_scope if m.conditions == new.conditions]
    if same_conditions:
        target = max(same_conditions, key=lambda m: m.recorded_at)
        if norm(target.value) == norm(new.value):
            return Decision("noop", target.id)
        labels = different_entity(target.claim, text)  # model
        if labels:
            old_label, new_label = labels
            return Decision(
                "split", target.id,
                old_scope=f"entity:{old_label}", new_scope=f"entity:{new_label}",
            )
        return Decision("supersede", target.id)
    return Decision("add")


def apply_decision(store: MemoryStore, decision: Decision, new: Memory) -> None:
    """Carry out a decision using the deterministic operators."""
    target = store.get(decision.target) if decision.target else None
    if decision.op == "add":
        store.add(new)
    elif decision.op == "supersede":
        if decision.new_conditions is not None:
            new.conditions = dict(decision.new_conditions)
        supersede(store, target, new)
    elif decision.op == "refine":
        refine(store, target, new)
    elif decision.op == "split":
        if decision.new_scope:
            new.scope = decision.new_scope
        split(store, target, new, old_scope=decision.old_scope)
    elif decision.op == "retract":
        retract(store, target)
    elif decision.op == "defer":
        defer(store, new)
    # "noop": nothing to change