import importlib
import json
import re
import sys
import time
from pathlib import Path

from consolidate import derive_memory
from extract import extract_claim
from pipeline import apply_decision, claim_to_memory, decide, known_claims
from readside import answer_question
from store import MemoryStore

args = sys.argv[1:]
if len(args) >= 2:
    scenarios = getattr(importlib.import_module(args[0]), args[1])
    label = args[1]
else:
    from scenarios import SCENARIOS as scenarios
    label = "SCENARIOS"
pattern = args[2] if len(args) >= 3 else ""
scenarios = [s for s in scenarios if pattern in s.id]
run_name = f"{label}_{pattern}" if pattern else label

report = open(f"report_{run_name}.txt", "w", encoding="utf-8")
records: list[dict] = []


def log(text: str = "") -> None:
    print(text, flush=True)
    report.write(text + "\n")
    report.flush()


def words(text: str) -> str:
    """Lowercase, with punctuation and underscores turned into single spaces."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def matches(got, expected) -> bool:
    """None must match None. Otherwise the answers match when one contains the
    other, or when all the words of one appear in the other (any order)."""
    if got is None or expected is None:
        return got is None and expected is None
    a, b = words(got), words(expected)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    ta, tb = set(a.split()), set(b.split())
    return ta <= tb or tb <= ta


def same_op(gold: str, pred: str) -> bool:
    """A gold 'split' is also satisfied by 'add' (stored side by side either way)."""
    return gold == pred or (gold == "split" and pred == "add")


def fmt(decision) -> str:
    return f"{decision.op}({decision.target})" if decision.target else decision.op


def run_scenario(s):
    store = MemoryStore()

    # ---- Write path: the model extracts, code decides and applies ----
    for i, o in enumerate(s.observations):
        mem_id = f"m{i + 1}"
        if o.gold_op == "derive":
            new = derive_memory(store, o.text, o.t, mem_id)
            store.add(new)
            log(f'  derive: "{o.text}"')
            log(f"    parents chosen: {new.parents}")
            continue

        claim = extract_claim(o.text, known_claims(store, o.t))
        new = claim_to_memory(claim, mem_id, o.t, o.text)
        decision = decide(store, new, o.text)
        verdict = "" if same_op(o.gold_op, decision.op) else "   <-- differs from gold"
        log(f'  write: "{o.text}"')
        log(f"    decided {fmt(decision)} (gold: {o.gold_op}){verdict}")
        try:
            apply_decision(store, decision, new)
        except ValueError as e:
            log(f"    could not apply: {e}")

    for m in store.memories.values():
        end = "now" if m.valid_until is None else m.valid_until
        marks = (" RETRACTED" if m.retracted else "") + (" FLAGGED" if m.flagged else "")
        parents = f" parents={m.parents}" if m.parents else ""
        log(f"    stored {m.id}: {m.subject}.{m.predicate} = {m.value} | "
            f"scope={m.scope} | if={m.conditions or '-'} | "
            f"valid [{m.valid_from}, {end}){marks}{parents}")

    # ---- Read path: the model finds the fact and checks situations ----
    flags, recs = [], []
    for q in s.queries:
        result, chosen, context = answer_question(store, q.text, q.t)
        got = result.answer.value if result.answer else None
        ok = matches(got, q.expected)
        flags.append(ok)
        recs.append({"scenario": s.id, "type": s.conflict_type, "query": q.text,
                     "role": q.role, "expected": q.expected, "got": got, "ok": bool(ok)})
        notes = "; ".join(f"{m.value} if {m.conditions}" for m in result.ambiguities)
        log(f'  ask: "{q.text}"')
        log(f"    chose: {chosen}  context: {context}")
        log(f"    answer={got}  expected={q.expected}  {'OK' if ok else 'WRONG'}"
            + (f"  (unsure about: {notes})" if notes else ""))
    return flags, recs


results = []  # (scenario, one True/False per query)
for s in scenarios:
    started = time.time()
    log(f"== {s.id} ({s.conflict_type})")
    try:
        flags, recs = run_scenario(s)
    except Exception as e:  # keep going: one bad scenario must not lose the run
        log(f"  ERROR: {type(e).__name__}: {e}")
        flags = [False] * len(s.queries)
        recs = [{"scenario": s.id, "type": s.conflict_type, "query": q.text,
                 "role": q.role, "expected": q.expected, "got": "ERROR", "ok": False}
                for q in s.queries]
    log(f"  ({time.time() - started:.0f}s)")
    results.append((s, flags))
    records.extend(recs)
    Path(f"results_{run_name}.json").write_text(
        json.dumps(records, indent=1), encoding="utf-8")

# ---- Summary ----
log()
log(f"{'scenario':<18}{'type':<14}result")
for s, flags in results:
    status = "PASS" if all(flags) else "FAIL"
    log(f"{s.id:<18}{s.conflict_type:<14}{status} ({sum(flags)}/{len(flags)})")

total_q = sum(len(f) for _, f in results)
log()
log(f"Queries correct: {sum(sum(f) for _, f in results)}/{total_q}")
log(f"Scenarios passed: {sum(all(f) for _, f in results)}/{len(results)}")

by_type: dict[str, list[int]] = {}
for s, flags in results:
    entry = by_type.setdefault(s.conflict_type, [0, 0])
    entry[0] += all(flags)
    entry[1] += 1
log("By type: " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in by_type.items()))

for role in ("default", "exception", "direct", "derived"):
    hits = [
        ok
        for s, flags in results
        for q, ok in zip(s.queries, flags)
        if q.role == role
    ]
    if hits:
        log(f"{role.capitalize()} accuracy: {sum(hits)}/{len(hits)}")

report.close()