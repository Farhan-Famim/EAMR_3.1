from evaluate import oracle, run
from readside import answer_question
from scenarios import SCENARIOS


def norm(text: str) -> str:
    return text.strip().lower().replace("_", " ")


def matches(got, expected) -> bool:
    if got is None or expected is None:
        return got is None and expected is None
    return norm(got) == norm(expected)


hits = total = 0
for s in SCENARIOS:
    print(f"== {s.id} ({s.conflict_type})")
    store = run(s, oracle)  # memories built from the gold answer key
    for q in s.queries:
        result, chosen, context = answer_question(store, q.text, q.t)
        got = result.answer.value if result.answer else None
        ok = matches(got, q.expected)
        total += 1
        hits += ok
        notes = "; ".join(f"{m.value} if {m.conditions}" for m in result.ambiguities)

        print(f'  "{q.text}"')
        print(f"    chose: {chosen}  context: {context}")
        print(f"    answer={got}  expected={q.expected}  {'OK' if ok else 'WRONG'}"
              + (f"  (unsure about: {notes})" if notes else ""))

print()
print(f"Summary: answers correct {hits}/{total}")