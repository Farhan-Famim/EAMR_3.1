from dataclasses import dataclass, field

from memory import Memory

OPERATORS = {"add", "supersede", "refine", "split", "retract", "defer", "derive"}


@dataclass
class Observation:
    """One thing the user says in one session."""
    t: int                          # session number
    text: str                       # what the user says (the only thing a model sees)
    gold_op: str                    # correct operator for this observation
    memory: Memory | None = None    # the memory it should become (None for retractions)
    target: str | None = None       # id of the older memory it revises, if any
    old_scope: str | None = None    # for split: scope to give the old memory


@dataclass
class Query:
    """A question asked at the end of a scenario."""
    text: str
    t: int
    subject: str
    predicate: str
    expected: str | None            # None means "nothing is known"
    context: dict[str, str] = field(default_factory=dict)
    scope: str = "global"
    role: str | None = None         # default/exception, or direct/derived


@dataclass
class Scenario:
    id: str
    conflict_type: str   # supersession, exception, scope_split, retraction, transient, ...
    observations: list[Observation]
    queries: list[Query]


def obs(
    t: int,
    text: str,
    gold_op: str,
    id: str | None = None,
    subject: str | None = None,
    predicate: str | None = None,
    value: str | None = None,
    conditions: dict[str, str] | None = None,
    scope: str = "global",
    target: str | None = None,
    old_scope: str | None = None,
    parents: list[str] | None = None,
) -> Observation:
    """Shortcut for writing observations: builds the gold memory from the text."""
    memory = None
    if id is not None:
        memory = Memory(
            id=id, subject=subject, predicate=predicate, value=value, claim=text,
            conditions=conditions or {}, scope=scope,
            valid_from=t, recorded_at=t, evidence=[f"Session {t}: {text}"],
            parents=parents or [],
        )
    return Observation(t, text, gold_op, memory, target, old_scope)


def validate(s: Scenario) -> None:
    """Catch typos in scenario definitions."""
    seen: set[str] = set()
    for o in s.observations:
        assert o.gold_op in OPERATORS, f"{s.id}: unknown operator {o.gold_op}"
        if o.target is not None:
            assert o.target in seen, f"{s.id}: target {o.target} is not defined earlier"
        if o.memory is not None:
            for p in o.memory.parents:
                assert p in seen, f"{s.id}: parent {p} is not defined earlier"
            assert o.memory.id not in seen, f"{s.id}: duplicate id {o.memory.id}"
            seen.add(o.memory.id)