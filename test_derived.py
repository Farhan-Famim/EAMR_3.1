from bench import validate
from evaluate import oracle, run, scenario_results
from scenarios_derived import DERIVED_SCENARIOS


def get(scenario_id: str):
    return next(s for s in DERIVED_SCENARIOS if s.id == scenario_id)


def test_derived_scenarios_are_valid():
    for s in DERIVED_SCENARIOS:
        validate(s)


def test_oracle_solves_every_derived_scenario():
    for s in DERIVED_SCENARIOS:
        assert all(scenario_results(s, oracle)), s.id


def test_partial_support_keeps_the_belief_flagged():
    store = run(get("der-02"), oracle)
    belief = store.get("m3")
    assert belief.flagged and not belief.retracted


def test_chain_is_fully_invalidated():
    store = run(get("der-03"), oracle)
    assert all(store.get(i).retracted for i in ("m1", "m2", "m3"))


def test_second_retraction_invalidates_a_flagged_belief():
    store = run(get("der-04"), oracle)
    assert store.get("m3").retracted