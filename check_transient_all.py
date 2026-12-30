import importlib
import sys

from judge import is_transient

if len(sys.argv) == 3:
    scenarios = getattr(importlib.import_module(sys.argv[1]), sys.argv[2])
else:
    from scenarios import SCENARIOS as scenarios

checked = false_alarms = misses = 0
for s in scenarios:
    for o in s.observations:
        if o.gold_op == "derive":
            continue  # written by the consolidator, not said by the user
        flagged = is_transient(o.text)
        gold_transient = o.gold_op == "defer"
        checked += 1
        if flagged and not gold_transient:
            false_alarms += 1
            print(f'FALSE ALARM {s.id} (gold {o.gold_op}): "{o.text}"')
        if gold_transient and not flagged:
            misses += 1
            print(f'MISSED      {s.id}: "{o.text}"')

print()
print(f"Checked {checked} sentences: {false_alarms} false alarms, {misses} missed transients")