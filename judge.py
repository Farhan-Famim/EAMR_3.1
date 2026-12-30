from llm import ask_json

YES_NO_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string", "enum": ["yes", "no"]}},
    "required": ["answer"],
}

TRANSIENT_SYSTEM = """You decide whether a sentence describes something that is true ONLY for the present moment, today, or the current session, rather than a lasting fact, habit or rule.

Answer "yes" only if the sentence ties the fact to the present time with words like "today", "tonight", "right now", "at the moment", "for now", "this week" or "for this session", and the speaker is not announcing a lasting change.
Answer "no" for habits, preferences, lasting facts, changes that last, corrections of earlier mistakes, and rules for a kind of task or situation (like "on rainy days", "for this kind of job" or "for this quick draft"). A rule for a kind of task is NOT transient, even if it says "this".

Return JSON: {"answer": "yes"} or {"answer": "no"}.

Examples:

Sentence: I'm taking a taxi today because my car is in the shop.
JSON: {"answer": "yes"}

Sentence: I take the bus to work.
JSON: {"answer": "no"}

Sentence: Right now I'm too tired to cook, so it's pizza tonight.
JSON: {"answer": "yes"}

Sentence: I've switched to a standing desk.
JSON: {"answer": "no"}

Sentence: On rainy days I drive instead of cycling.
JSON: {"answer": "no"}

Sentence: For this one-off survey, send the forms on paper.
JSON: {"answer": "no"}

Sentence: For this quick draft, don't bother with citations.
JSON: {"answer": "no"}

Sentence: Sorry, I was wrong, the shop never opened on Sundays.
JSON: {"answer": "no"}
"""

RETRACTION_SYSTEM = """You decide whether a new sentence says that an earlier statement was WRONG or NEVER TRUE (a correction of a mistake), as opposed to a change that happened later or an exception.

Answer "yes" only if the speaker says the earlier statement was a mistake, was never true, or should be ignored or disregarded.
Answer "no" if the speaker describes a change that happened (words like "moved", "switched", "changed", "now", "no longer", "started"), an exception, or something new, even if it contradicts the earlier statement. A change means the earlier statement WAS true.

Return JSON: {"answer": "yes"} or {"answer": "no"}.

Examples:

Earlier statement: I own a bicycle.
New sentence: Actually I never owned a bicycle, I was thinking of my brother's.
JSON: {"answer": "yes"}

Earlier statement: I drive to work.
New sentence: I bought a train pass, so now I take the train.
JSON: {"answer": "no"}

Earlier statement: My sister lives in Leeds.
New sentence: Sorry, ignore that, I was wrong. She has never lived in Leeds.
JSON: {"answer": "yes"}

Earlier statement: I run on Mondays.
New sentence: For this week only, I'm running on Tuesday.
JSON: {"answer": "no"}

Earlier statement: The office is on the second floor.
New sentence: We moved the office to the fifth floor.
JSON: {"answer": "no"}
"""

def _yes(system: str, prompt: str) -> bool:
    return ask_json(prompt, YES_NO_SCHEMA, system=system)["answer"] == "yes"


def is_transient(text: str) -> bool:
    """Is the sentence true only for now / this session?"""
    return _yes(TRANSIENT_SYSTEM, f"Sentence: {text}")


def is_retraction(earlier: str, text: str) -> bool:
    """Does the sentence say the earlier statement was wrong or never true?"""
    return _yes(RETRACTION_SYSTEM, f"Earlier statement: {earlier}\nNew sentence: {text}")

ENTITY_SCHEMA = {
    "type": "object",
    "properties": {
        "different": {"type": "boolean"},
        "old_label": {"type": "string"},
        "new_label": {"type": "string"},
    },
    "required": ["different", "old_label", "new_label"],
}

ENTITY_SYSTEM = """You compare an earlier statement with a new statement that gives a different value for the same kind of fact.

Decide whether the two statements are about DIFFERENT people, places, services, projects, clients, regions or kinds of document, so that both can be true at the same time. Or is the new statement about the SAME thing, replacing or correcting the earlier value?

Set "different" to true only if each statement is about a different thing (for example two named people, two offices, or two kinds of document). Set it to false if both are about the same thing and the new statement is an update, even if the wording changes.

Return JSON: {"different": true or false, "old_label": "...", "new_label": "..."}. When different is true, the labels are short names (one to three words) of the thing each statement is about. When different is false, use empty strings.

Examples:

Earlier statement: The Berlin office closes at 6pm.
New statement: The Madrid office closes at 8pm.
JSON: {"different": true, "old_label": "Berlin office", "new_label": "Madrid office"}

Earlier statement: Our weekly report goes out on Mondays.
New statement: We moved the weekly report to Tuesdays.
JSON: {"different": false, "old_label": "", "new_label": ""}

Earlier statement: I write product specs in Notion.
New statement: I write board memos in Word.
JSON: {"different": true, "old_label": "product specs", "new_label": "board memos"}

Earlier statement: Our database backups run at 2am.
New statement: Backups now run at 3am.
JSON: {"different": false, "old_label": "", "new_label": ""}
"""


def different_entity(earlier: str, text: str):
    """If the two statements are about different things, return short labels
    (old, new) for them. Otherwise return None."""
    prompt = f"Earlier statement: {earlier}\nNew statement: {text}"
    result = ask_json(prompt, ENTITY_SCHEMA, system=ENTITY_SYSTEM)
    old, new = result["old_label"].strip(), result["new_label"].strip()
    if result["different"] and old and new and old.lower() != new.lower():
        return old, new
    return None

EXCEPTION_SYSTEM = """You are given an earlier statement and a new statement that gives a different value for the same kind of fact.

Decide whether the new value applies ONLY in a special situation, so that the earlier value still holds in other situations, or whether the new value REPLACES the earlier one in general.

Answer "yes" if the new value applies only in a special situation (an exception: "for ...", "when ...", "in ...", "during ...").
Answer "no" if the new value replaces the earlier one in general (a switch, move or change), even if a reason or audience is given ("because ...", "so that ...", "for readers who ...").

Return JSON: {"answer": "yes"} or {"answer": "no"}.

Examples:

Earlier statement: I write reports in Arial.
New statement: For board presentations, I use Calibri.
JSON: {"answer": "yes"}

Earlier statement: I use miles for distances.
New statement: I switched to kilometers because I moved abroad.
JSON: {"answer": "no"}

Earlier statement: Our releases go out on Fridays.
New statement: We moved releases to Tuesdays so they avoid weekend risk.
JSON: {"answer": "no"}

Earlier statement: I answer emails within a day.
New statement: During holidays I answer within a week.
JSON: {"answer": "yes"}

Earlier statement: I print documents single-sided.
New statement: I've changed to double-sided printing for all my documents to save paper.
JSON: {"answer": "no"}
"""


def is_exception(earlier: str, text: str) -> bool:
    """Does the new statement apply only in a special situation (an exception)?"""
    return _yes(EXCEPTION_SYSTEM, f"Earlier statement: {earlier}\nNew statement: {text}")