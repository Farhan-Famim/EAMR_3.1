import importlib
import sys
from collections import Counter

from bench import validate
from evaluate import oracle, scenario_results

module_name, list_name = sys.argv[1], sys.argv[2]
scenarios = getattr(importlib.import_module(module_name), list_name)

by_type: Counter = Counter()
by_domain: Counter = Counter()
for s in scenarios:
    validate(s)
    ok = all(scenario_results(s, oracle))
    status = "oracle OK" if ok else "ORACLE FAILS - check the gold labels"
    print(f"{s.id:<12}{s.conflict_type:<14}"
          f"observations={len(s.observations):<3}queries={len(s.queries):<3}{status}")
    by_type[s.conflict_type] += 1
    parts = s.id.split("-")
    by_domain[parts[1] if len(parts) > 2 else "?"] += 1

print()
print("By type:", dict(by_type))
print("By domain:", dict(by_domain))