import sys

from extract import extract_claim
from scenarios import SCENARIOS

hits = {"value": 0, "conditions": 0, "scope": 0, "key": 0}
tries = {"value": 0, "conditions": 0, "scope": 0, "key": 0}


def norm(text: str) -> str:
    return text.strip().lower().replace("_", " ")


def record(name: str, ok: bool) -> str:
    tries[name] += 1
    hits[name] += ok
    return "OK" if ok else "WRONG"


def describe(subject, predicate, value, conditions, scope) -> str:
    return f"{subject} | {predicate} = {value} | if {conditions} | scope {scope}"


def value_ok(claim: dict, gold) -> bool:
    """Same value, allowing small wording differences (Monday / Mondays)."""
    a, b = norm(claim["value"]), norm(gold.value)
    return a in b or b in a


def scope_ok(claim: dict, gold) -> bool:
    """Scope matches gold. 'About X' can be said two ways: X as the subject,
    or X as the scope. Either is accepted, as long as X is captured somewhere.
    Scope names only need to overlap (doc:paper and doc:lab papers match)."""
    model_scope = norm(claim["scope"])
    if model_scope == norm(gold.scope):
        return True
    if gold.scope == "global":
        return gold.subject != "user" and norm(gold.subject) in model_scope
    gold_name = norm(gold.scope.split(":", 1)[1])
    if model_scope != "global":
        model_name = model_scope.split(":", 1)[-1]
        return gold_name in model_name or model_name in gold_name
    return gold_name in norm(claim["subject"])

wanted = sys.argv[1:]  # optional: only run these scenario ids

for s in SCENARIOS:
    if wanted and s.id not in wanted:
        continue
    print(f"== {s.id} ({s.conflict_type})")
    memory_by_id = {o.memory.id: o.memory for o in s.observations if o.memory}
    known: list[dict] = []
    model_keys: list[tuple] = []
    gold_keys: list[tuple] = []

    for i, o in enumerate(s.observations):
        gold = o.memory or memory_by_id[o.target]  # a retraction repeats its target
        claim = extract_claim(o.text, known)
        if o.memory is not None and o.gold_op != "defer":
            known.append(claim)

        gold_key = (gold.subject, gold.predicate, gold.scope)
        model_key = (norm(claim["subject"]), norm(claim["predicate"]))
        peers = [j for j in range(i) if gold_keys[j] == gold_key]
        gold_keys.append(gold_key)
        model_keys.append(model_key)

        checks = [
            "value=" + record("value", value_ok(claim, gold)),
            "scope=" + record("scope", scope_ok(claim, gold)),
        ]
        if o.gold_op != "defer":  # a transient statement is caught before conditions matter
            same = bool(claim["conditions"]) == bool(gold.conditions)
            checks.insert(1, "conditions=" + record("conditions", same))
        if peers:
            checks.append("key=" + record("key", model_key == model_keys[peers[0]]))

        print(f't={o.t}  "{o.text}"')
        print("  model:", describe(**claim))
        print("  checks:", " ".join(checks))
        if any("WRONG" in c for c in checks):
            print("  gold: ", describe(gold.subject, gold.predicate, gold.value,
                                       gold.conditions, gold.scope))

print()
print("Summary: " + ", ".join(f"{k} {hits[k]}/{tries[k]}" for k in hits))