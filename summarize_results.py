import glob
import json
import sys
from collections import defaultdict

prefix = sys.argv[1]
records: list[dict] = []
for path in sorted(glob.glob(f"{prefix}*.json")):
    records += json.load(open(path, encoding="utf-8"))

by_scenario: dict[str, list[dict]] = defaultdict(list)
for r in records:
    by_scenario[r["scenario"]].append(r)

passed = sum(all(r["ok"] for r in rs) for rs in by_scenario.values())
queries_ok = sum(r["ok"] for r in records)
print(f"Scenarios passed: {passed}/{len(by_scenario)}")
print(f"Queries correct: {queries_ok}/{len(records)}")

by_type: dict[str, list[int]] = {}
for rs in by_scenario.values():
    entry = by_type.setdefault(rs[0]["type"], [0, 0])
    entry[0] += all(r["ok"] for r in rs)
    entry[1] += 1
print("By type: " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(by_type.items())))

for role in ("default", "exception", "direct", "derived"):
    hits = [r["ok"] for r in records if r["role"] == role]
    if hits:
        print(f"{role.capitalize()} accuracy: {sum(hits)}/{len(hits)}")

print()
print("Mistakes:")
for r in records:
    if not r["ok"]:
        print(f'  {r["scenario"]}: "{r["query"]}"  expected={r["expected"]}  got={r["got"]}')


#python check_end_to_end.py scenarios_handwritten HANDWRITTEN_SCENARIOS "-exc-"
#python check_end_to_end.py scenarios_handwritten HANDWRITTEN_SCENARIOS "-sup-"
#python check_end_to_end.py scenarios_handwritten HANDWRITTEN_SCENARIOS "-scp-"
#python check_end_to_end.py scenarios_handwritten HANDWRITTEN_SCENARIOS "-ret-"
#python check_end_to_end.py scenarios_handwritten HANDWRITTEN_SCENARIOS "-tra-"