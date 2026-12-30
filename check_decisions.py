from collections import Counter

from extract import extract_claim
from pipeline import Decision, apply_decision, claim_to_memory, decide, known_claims
from scenarios import SCENARIOS
from store import MemoryStore


def same_op(gold: str, pred: str) -> bool:
    """A gold 'split' is also satisfied by 'add' (the new memory is stored
    next to the old one either way)."""
    return gold == pred or (gold == "split" and pred == "add")


def fmt(op: str, target: str | None) -> str:
    return f"{op}({target})" if target else op


op_hits = total = target_hits = target_total = 0
mistakes: Counter = Counter()

for s in SCENARIOS:
    print(f"== {s.id} ({s.conflict_type})")
    store = MemoryStore()
    for i, o in enumerate(s.observations):
        claim = extract_claim(o.text, known_claims(store, o.t))
        mem_id = o.memory.id if o.memory else f"r{i}"
        new = claim_to_memory(claim, mem_id, o.t, o.text)
        pred = decide(store, new, o.text)

        ok = same_op(o.gold_op, pred.op)
        total += 1
        op_hits += ok
        verdict = "OK" if ok else "WRONG"
        if not ok:
            mistakes[(o.gold_op, pred.op)] += 1
        if o.target and pred.op == o.gold_op:
            target_total += 1
            hit = pred.target == o.target
            target_hits += hit
            if not hit:
                verdict += " (wrong memory revised)"

        print(f't={o.t}  "{o.text}"')
        print(f"  gold={fmt(o.gold_op, o.target)}  "
              f"predicted={fmt(pred.op, pred.target)}  {verdict}")

        # Teacher forcing: apply the CORRECT operator, so one mistake can't snowball
        try:
            apply_decision(store, Decision(o.gold_op, o.target), new)
        except ValueError as e:
            print(f"  (gold operator could not be applied to the model's memory: {e};"
                  " adding it instead)")
            store.add(new)

print()
print(f"Summary: operator {op_hits}/{total}, right memory revised {target_hits}/{target_total}")
for (gold, pred), n in mistakes.items():
    print(f"  gold {gold} -> predicted {pred}: {n}")