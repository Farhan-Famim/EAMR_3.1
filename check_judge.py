from judge import is_transient, is_retraction
from scenarios import SCENARIOS

tries = {"transient": 0, "retraction": 0}
hits = {"transient": 0, "retraction": 0}

for s in SCENARIOS:
    print(f"== {s.id} ({s.conflict_type})")
    for i in range(1, len(s.observations)):
        o = s.observations[i]
        earlier = s.observations[i - 1].text

        pred_t = is_transient(o.text)
        pred_r = is_retraction(earlier, o.text)
        gold_t = o.gold_op == "defer"
        gold_r = o.gold_op == "retract"

        tries["transient"] += 1
        hits["transient"] += pred_t == gold_t
        tries["retraction"] += 1
        hits["retraction"] += pred_r == gold_r

        print(f'  "{o.text}"')
        print(f"    transient : model={pred_t!s:<5} gold={gold_t!s:<5} "
              f"{'OK' if pred_t == gold_t else 'WRONG'}")
        print(f"    retraction: model={pred_r!s:<5} gold={gold_r!s:<5} "
              f"{'OK' if pred_r == gold_r else 'WRONG'}")

print()
print("Summary: " + ", ".join(f"{k} {hits[k]}/{tries[k]}" for k in hits))