from memory import Memory
from store import MemoryStore
from operators import split, retract, defer
from read import recall, recall_with_notes
from bench import validate
from scenarios import SCENARIOS
from evaluate import oracle, scenario_results
from replay import store  # the store built by the nine-session replay


def value(m):
    return m.value if m else None


def make(id, predicate, val, t, scope="global"):
    return Memory(
        id=id, subject="user", predicate=predicate, value=val,
        claim=f"{val}.", scope=scope, valid_from=t, recorded_at=t,
    )


# ---- Read path ----

def test_default_vs_exception():
    assert value(recall(store, "user", "deploys_on", t=10)) == "Kubernetes"
    ctx = {"task_type": "experiment"}
    assert value(recall(store, "user", "deploys_on", context=ctx, t=10)) == "Docker"


def test_history_follows_valid_time():
    assert value(recall(store, "VisionX", "framework", t=4)) == "PyTorch"
    assert value(recall(store, "VisionX", "framework", t=10)) == "JAX"


def test_retracted_memory_is_never_returned():
    assert recall(store, "user", "editor", t=10) is None


def test_scopes_are_kept_apart():
    b = recall(store, "user", "uses_database", scope="project:B", t=10)
    a = recall(store, "user", "uses_database", scope="project:A", t=10)
    assert value(b) == "Postgres"
    assert value(a) == "MySQL"
    assert recall(store, "user", "uses_database", t=10) is None


def test_ambiguity_note_only_when_context_is_missing():
    r = recall_with_notes(store, "user", "deploys_on", t=10)
    assert value(r.answer) == "Kubernetes"
    assert [m.value for m in r.ambiguities] == ["Docker"]

    ctx = {"task_type": "service"}
    r = recall_with_notes(store, "user", "deploys_on", context=ctx, t=10)
    assert value(r.answer) == "Kubernetes" and r.ambiguities == []

    ctx = {"task_type": "experiment"}
    r = recall_with_notes(store, "user", "deploys_on", context=ctx, t=10)
    assert value(r.answer) == "Docker" and r.ambiguities == []


# ---- Operators ----

def test_split_ends_the_conflict():
    s = MemoryStore()
    mysql = make("m1", "uses_database", "MySQL", 1)
    postgres = make("m2", "uses_database", "Postgres", 5, scope="project:B")
    s.add(mysql)
    assert [m.id for m in s.find_conflicts(postgres)] == ["m1"]
    split(s, mysql, postgres, old_scope="project:A")
    assert s.find_conflicts(postgres) == []


def test_retract_removes_memory_from_conflicts():
    s = MemoryStore()
    jax = make("m1", "used_framework", "JAX", 2)
    other = make("m2", "used_framework", "PyTorch", 3)
    s.add(jax)
    assert [m.id for m in s.find_conflicts(other)] == ["m1"]
    retract(s, jax)
    assert not jax.is_valid_at(3)
    assert s.find_conflicts(other) == []


def test_defer_stays_in_working_memory():
    s = MemoryStore()
    defer(s, make("m1", "has_gpu", "no", 7))
    assert len(s.memories) == 0 and len(s.working) == 1
    s.end_session()
    assert s.working == []


# ---- Benchmark ----

def test_benchmark_definitions_are_valid():
    for s in SCENARIOS:
        validate(s)


def test_oracle_solves_every_scenario():
    for s in SCENARIOS:
        assert all(scenario_results(s, oracle)), s.id