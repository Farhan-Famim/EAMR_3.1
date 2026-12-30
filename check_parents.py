import copy
import importlib
import sys

from consolidate import choose_parents
from evaluate import oracle
from scenarios_derived import DERIVED_SCENARIOS
from store import MemoryStore

if len(sys.argv) == 3:
    scenarios = getattr(importlib.import_module(sys.argv[1]), sys.argv[2])
else:
    scenarios = DERIVED_SCENARIOS

hits = total = missed_total = extra_total = 0
for s in scenarios:
    store = MemoryStore()
    for o in copy.deepcopy(s.observations):
        if o.gold_op == "derive":
            gold = set(o.memory.parents)
            predicted = set(choose_parents(store, o.text, o.t))
            missed = sorted(gold - predicted)
            extra = sorted(predicted - gold)
            ok = not missed and not extra
            total += 1
            hits += ok
            missed_total += len(missed)
            extra_total += len(extra)
            print(f'{s.id} t={o.t}  "{o.text}"')
            print(f"  gold: {sorted(gold)}   predicted: {sorted(predicted)}   "
                  f"{'OK' if ok else 'WRONG'}")
            if missed:
                print(f"  missed (stale-belief risk): {missed}")
            if extra:
                print(f"  extra (false-flag risk): {extra}")
        oracle(store, o)  # continue from the gold answer key

print()
print(f"Summary: exactly right {hits}/{total}, "
      f"missed parents {missed_total}, extra parents {extra_total}")