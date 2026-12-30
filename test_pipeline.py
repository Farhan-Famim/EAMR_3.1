import pipeline
from memory import Memory
from pipeline import decide, values_overlap
from store import MemoryStore


def mem(id: str, value: str, t: int) -> Memory:
    return Memory(
        id=id, subject="payments api", predicate="framework", value=value,
        claim=f"The payments API uses {value}.", valid_from=t, recorded_at=t,
    )


def stub_judges(monkeypatch, retraction=False, transient=False, exception=False, entity=None):
    monkeypatch.setattr(pipeline, "is_retraction", lambda earlier, text: retraction)
    monkeypatch.setattr(pipeline, "is_transient", lambda text: transient)
    monkeypatch.setattr(pipeline, "is_exception", lambda earlier, text: exception)
    monkeypatch.setattr(pipeline, "different_entity", lambda earlier, text: entity)


def test_values_overlap_pairs():
    assert values_overlap("HMAC-SHA512", "HMAC-SHA512 signatures")
    assert values_overlap("every Tuesday afternoon", "never free on Tuesday afternoons")
    assert values_overlap("5g of creatine", "5g of creatine daily")
    assert not values_overlap("Flask", "FastAPI")
    assert not values_overlap("title case", "sentence case")
    assert not values_overlap("Apache Airflow", "Dagster")


def test_migration_is_not_a_retraction(monkeypatch):
    stub_judges(monkeypatch, retraction=True)
    store = MemoryStore()
    store.add(mem("m1", "Flask", 1))
    decision = decide(store, mem("m2", "FastAPI", 5), "We migrated from Flask to FastAPI.")
    assert (decision.op, decision.target) == ("supersede", "m1")


def test_real_retraction_still_retracts(monkeypatch):
    stub_judges(monkeypatch, retraction=True)
    store = MemoryStore()
    store.add(mem("m1", "Flask", 1))
    decision = decide(store, mem("m2", "Flask", 5), "Actually we never used Flask.")
    assert (decision.op, decision.target) == ("retract", "m1")


def test_no_content_words_trusts_the_judge(monkeypatch):
    stub_judges(monkeypatch, retraction=True)
    store = MemoryStore()
    store.add(mem("m1", "us-west-2", 1))
    decision = decide(store, mem("m2", "no", 5), "There was never a replica there.")
    assert (decision.op, decision.target) == ("retract", "m1")