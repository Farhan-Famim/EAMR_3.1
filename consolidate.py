from extract import extract_claim
from llm import ask_json
from memory import Memory
from pipeline import claim_to_memory, known_claims
from store import MemoryStore

PARENTS_SYSTEM = """You decide which stored facts support an inference about a user.

You are given a numbered list of facts and one inference. Choose every fact that the inference plausibly depends on, including through common knowledge (for example, a tool or practice that is known for a certain style or habit). Do not choose facts that have nothing to do with the inference. If no fact supports the inference, return an empty list.

Facts marked (inference) were themselves derived from other facts. If the new inference builds on one of them, choose it.

Return JSON: {"supporting": ["<number>", ...]}.

Examples:

Facts:
1) I find open-plan offices too noisy.
2) I'm saving up for a bicycle.
3) I usually work from libraries.
Inference: The user prefers quiet places for work.
JSON: {"supporting": ["1", "3"]}

Facts:
1) I write all my services in Rust.
2) I like hiking.
Inference: The user prefers statically typed languages.
JSON: {"supporting": ["1"]}

Facts:
1) I always add chili sauce to my noodles.
2) I'm learning the violin.
Inference: The user probably likes spicy food.
JSON: {"supporting": ["1"]}

Facts:
1) I bake bread every weekend.
2) (inference) The user enjoys hands-on kitchen hobbies.
Inference: The user would enjoy cooking class suggestions.
JSON: {"supporting": ["2"]}

Facts:
1) I like hiking.
2) I'm learning the violin.
Inference: The user owns a car.
JSON: {"supporting": []}
"""


def ancestors(store: MemoryStore, memory_id: str) -> set[str]:
    """Everything this memory was derived from, directly or indirectly."""
    found: set[str] = set()
    start = store.memories.get(memory_id)
    stack = list(start.parents) if start else []
    while stack:
        p = stack.pop()
        if p in found or p not in store.memories:
            continue
        found.add(p)
        stack.extend(store.memories[p].parents)
    return found


def drop_covered(store: MemoryStore, ids: list[str]) -> list[str]:
    """If a chosen memory was derived from another chosen memory, keep only
    the derived one: retracting the root reaches it through that chain anyway."""
    covered: set[str] = set()
    for i in ids:
        covered |= ancestors(store, i)
    return [i for i in ids if i not in covered]


def choose_parents(store: MemoryStore, text: str, t: int) -> list[str]:
    """Which currently valid memories does this inference rest on?"""
    candidates = [m for m in store.memories.values() if m.is_valid_at(t)]
    if not candidates:
        return []
    lines = [
        f"{i}) {'(inference) ' if m.parents else ''}{m.claim}"
        for i, m in enumerate(candidates, start=1)
    ]
    numbers = [str(i) for i in range(1, len(candidates) + 1)]
    schema = {
        "type": "object",
        "properties": {
            "supporting": {"type": "array", "items": {"type": "string", "enum": numbers}}
        },
        "required": ["supporting"],
    }
    prompt = "Facts:\n" + "\n".join(lines) + f"\nInference: {text}"
    chosen = ask_json(prompt, schema, system=PARENTS_SYSTEM)["supporting"]
    picked = sorted({int(n) for n in chosen})
    return drop_covered(store, [candidates[n - 1].id for n in picked])


def derive_memory(store: MemoryStore, text: str, t: int, mem_id: str) -> Memory:
    """Build a derived memory: extract its claim, then record what supports it."""
    claim = extract_claim(text, [])  # no naming hints: a belief is a new property
    memory = claim_to_memory(claim, mem_id, t, text)
    memory.parents = choose_parents(store, text, t)
    return memory