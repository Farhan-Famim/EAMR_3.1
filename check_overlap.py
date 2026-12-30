# Check that the sealed set doesn't overlap the development data

import difflib
import importlib
import re
import sys

from scenarios import SCENARIOS
from scenarios_derived import DERIVED_SCENARIOS
from scenarios_demos import DEMO_SCENARIOS
from scenarios_handwritten import HANDWRITTEN_SCENARIOS


def key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


sealed = getattr(importlib.import_module(sys.argv[1]), sys.argv[2])

seen: dict[str, str] = {}
for group in (SCENARIOS, DERIVED_SCENARIOS, DEMO_SCENARIOS, HANDWRITTEN_SCENARIOS):
    for s in group:
        for o in s.observations:
            seen[key(o.text)] = s.id
        for q in s.queries:
            seen[key(q.text)] = s.id

overlaps = 0
for s in sealed:
    texts = [o.text for o in s.observations] + [q.text for q in s.queries]
    for text in texts:
        close = difflib.get_close_matches(key(text), list(seen), n=1, cutoff=0.85)
        if close:
            overlaps += 1
            print(f'SIMILAR {s.id}: "{text}"  ~  {seen[close[0]]}')
print(f"{overlaps} similar sentences")