from llm import ask_json
from memory import Memory
from read import RecallResult, recall_with_notes
from store import MemoryStore
from judge import YES_NO_SCHEMA

THREE_WAY_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string", "enum": ["yes", "no", "unknown"]}},
    "required": ["answer"],
}

KEY_SYSTEM = """You match a request to the stored fact that tells how to carry it out or answer it. You are given a numbered list of stored facts and a request. The request may be a question or an instruction.

Choose the number of the fact that is relevant to the request, or "none" only if no stored fact has anything to do with it.

Notes:
- A stored fact with a plain value is a default. It applies even when the request mentions a situation that is not listed. A value marked "if ..." applies only in that situation.
- The facts shown are the ones that were true at the time the request refers to, so a request about the past can match a fact that has since changed.
- If the request names a particular project, person or document, choose the fact stored for that one.

Return JSON: {"choice": "<number or none>"}.

Examples:

Stored facts:
1) user | commute_mode | scope global: 8:15 train
2) user | study_place | scope global: library (if period = exams)
Request: How do I get to campus tomorrow?
JSON: {"choice": "1"}

Stored facts:
1) user | contact_preference | scope person:Dana: phone calls
2) user | contact_preference | scope person:Raj: email
Request: How should I contact Raj?
JSON: {"choice": "2"}

Stored facts:
1) user | report_format | scope global: Word; PDF (if audience = clients)
Request: Prepare the weekly report for the finance team.
JSON: {"choice": "1"}

Stored facts:
1) user | favorite_editor | scope global: Vim
Request: Which editor did I use before I switched?
JSON: {"choice": "1"}

Stored facts:
1) user | commute_mode | scope global: 8:15 train
Request: What is my favorite color?
JSON: {"choice": "none"}
"""

SITUATION_SYSTEM = """You decide whether a request involves a particular situation. You are told which stored fact the situation belongs to.

Answer "yes" only if the request itself states the situation, or uses a word or phrase that names it (for example "rainy" for weather = rain).
Answer "no" if the request is clearly about a different situation, so the given situation does not apply.
Answer "unknown" if the request does not say enough to tell.
When you are unsure between "yes" and "unknown", answer "unknown": a missing "yes" is harmless, but a wrong "yes" is not.

Return JSON: {"answer": "yes"}, {"answer": "no"} or {"answer": "unknown"}.

Examples:

Fact: clothing
Situation: weather = rain
Request: What should I wear for the rainy walk to the office?
JSON: {"answer": "yes"}

Fact: clothing
Situation: weather = rain
Request: What should I wear for the walk to the office?
JSON: {"answer": "unknown"}

Fact: message_tone
Situation: audience = customers
Request: Write a short note for the engineering team.
JSON: {"answer": "no"}

Fact: message_tone
Situation: audience = customers
Request: Write the announcement.
JSON: {"answer": "unknown"}

Fact: study_place
Situation: period = exams
Request: Plan my study schedule for the final exams next week.
JSON: {"answer": "yes"}

Fact: opening_time
Situation: day = saturday
Request: What time does the market open on Wednesday?
JSON: {"answer": "no"}

Fact: login_method
Situation: mode = online
Request: How do I join the online workshop next week?
JSON: {"answer": "yes"}

Fact: report_format
Situation: purpose = draft
Request: Prepare the final report for the board.
JSON: {"answer": "no"}

Fact: report_format
Situation: purpose = draft
Request: Prepare the report for the board.
JSON: {"answer": "unknown"}
"""

def describe_group(memories: list[Memory]) -> str:
    parts = []
    for m in memories:
        if m.conditions:
            cond = ", ".join(f"{k} = {v}" for k, v in m.conditions.items())
            parts.append(f"{m.value} (if {cond})")
        else:
            parts.append(m.value)
    return "; ".join(parts)

RELEVANCE_SYSTEM = """You decide whether a stored topic is relevant to a request. The request may be a question or an instruction.

You are shown only the topic (who or what it is about, and which property). Judge by the topic alone. Do not worry about particular values, days or situations in the request: a topic about opening hours is relevant to any request about opening hours, whichever day it mentions.

Answer "yes" if knowing this topic could help answer the request or carry it out.
Answer "no" if the topic is about something different.

Return JSON: {"answer": "yes"} or {"answer": "no"}.

Examples:

Stored topic: user | commute mode
Request: How do I get to campus tomorrow?
JSON: {"answer": "yes"}

Stored topic: user | commute mode
Request: What is my favorite color?
JSON: {"answer": "no"}

Stored topic: user | report format
Request: Prepare the weekly report for the finance team.
JSON: {"answer": "yes"}

Stored topic: user | favorite editor
Request: Which editor did I use before I switched?
JSON: {"answer": "yes"}

Stored topic: user | gym days
Request: Which database does Project A use?
JSON: {"answer": "no"}

Stored topic: user | opening hours
Request: What time does it open on Wednesday?
JSON: {"answer": "yes"}
"""


def is_relevant(topic: str, question: str) -> bool:
    prompt = f"Stored topic: {topic}\nRequest: {question}"
    return ask_json(prompt, YES_NO_SCHEMA, system=RELEVANCE_SYSTEM)["answer"] == "yes"

def choose_fact(store: MemoryStore, question: str, t: int):
    """Which stored (subject, predicate, scope) is the request relevant to?"""
    groups: dict[tuple[str, str, str], list[Memory]] = {}
    for m in store.memories.values():
        if m.is_valid_at(t):
            groups.setdefault((m.subject, m.predicate, m.scope), []).append(m)
    if not groups:
        return None
    keys = list(groups)
    if len(keys) == 1:
        subj, pred, _scope = keys[0]
        topic = f"{subj} | {pred.replace('_', ' ')}"
        return keys[0] if is_relevant(topic, question) else None
    lines = [
        f"{i}) {subj} | {pred} | scope {scope}: {describe_group(groups[(subj, pred, scope)])}"
        for i, (subj, pred, scope) in enumerate(keys, start=1)
    ]
    schema = {
        "type": "object",
        "properties": {
            "choice": {
                "type": "string",
                "enum": [str(i) for i in range(1, len(keys) + 1)] + ["none"],
            }
        },
        "required": ["choice"],
    }
    prompt = "Stored facts:\n" + "\n".join(lines) + f"\nRequest: {question}"
    choice = ask_json(prompt, schema, system=KEY_SYSTEM)["choice"]
    return None if choice == "none" else keys[int(choice) - 1]


def situation_context(
    store: MemoryStore, subject: str, predicate: str, scope: str,
    question: str, t: int,
) -> dict[str, str]:
    """For each condition stored on this fact, does the request involve it?"""
    pairs: list[tuple[str, str]] = []
    for m in store.memories.values():
        if (
            m.subject == subject
            and m.predicate == predicate
            and m.is_valid_at(t)
            and m.scope in (scope, "global")
        ):
            for k, v in m.conditions.items():
                if (k, v) not in pairs:
                    pairs.append((k, v))

    context: dict[str, str] = {}
    for k, v in pairs:
        prompt = f"Fact: {predicate}\nSituation: {k} = {v}\nRequest: {question}"
        answer = ask_json(prompt, THREE_WAY_SCHEMA, system=SITUATION_SYSTEM)["answer"]
        if answer == "yes":
            context[k] = v                       # a "yes" always wins
        elif answer == "no":
            context.setdefault(k, f"not {v}")    # clearly a different situation
        # "unknown": leave it out, so recall reports an ambiguity note
    return context


def answer_question(store: MemoryStore, question: str, t: int):
    """Returns (RecallResult, chosen fact, context used)."""
    chosen = choose_fact(store, question, t)
    if chosen is None:
        return RecallResult(None), None, {}
    subject, predicate, scope = chosen
    context = situation_context(store, subject, predicate, scope, question, t)
    result = recall_with_notes(
        store, subject, predicate, context=context, scope=scope, t=t
    )
    return result, chosen, context