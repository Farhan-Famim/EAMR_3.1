from bench import Scenario, Query, obs

DEMO_SCENARIOS = [
    # EXCEPTION (food): a default, two distractors, then an exception
    Scenario(
        id="exc-fd-01", conflict_type="exception",
        observations=[
            obs(1, "I like my curry mild.", "add", id="m1",
                subject="user", predicate="curry_spice_level", value="mild"),
            obs(1, "I'm learning to cook Thai food.", "add", id="m2",
                subject="user", predicate="cooking_interest", value="Thai food"),
            obs(3, "My cousin is visiting in March.", "add", id="m3",
                subject="user", predicate="upcoming_visit", value="cousin in March"),
            obs(5, "Mild is my usual, but at my favorite Thai place I want it extra hot.",
                "refine", id="m4", subject="user", predicate="curry_spice_level",
                value="extra hot", conditions={"place": "favorite Thai place"},
                target="m1"),
        ],
        queries=[
            Query("What spice level should I pick for the curry I'm cooking on Sunday?",
                  t=9, subject="user", predicate="curry_spice_level", expected="mild",
                  context={"place": "home"}, role="default"),
            Query("I'm at my favorite Thai place, what spice level should I order?",
                  t=9, subject="user", predicate="curry_spice_level",
                  expected="extra hot",
                  context={"place": "favorite Thai place"}, role="exception"),
        ],
    ),
    # SUPERSESSION (scheduling): the old value becomes history
    Scenario(
        id="sup-sc-01", conflict_type="supersession",
        observations=[
            obs(1, "My piano lesson is on Wednesdays.", "add", id="m1",
                subject="user", predicate="piano_lesson_day", value="Wednesdays"),
            obs(2, "I'm saving up for a new laptop.", "add", id="m2",
                subject="user", predicate="saving_goal", value="new laptop"),
            obs(3, "I walk the dog at 7am.", "add", id="m3",
                subject="user", predicate="dog_walk_time", value="7am"),
            obs(6, "I moved my piano lesson to Fridays.", "supersede", id="m4",
                subject="user", predicate="piano_lesson_day", value="Fridays",
                target="m1"),
        ],
        queries=[
            Query("Which day is my piano lesson now?", t=9,
                  subject="user", predicate="piano_lesson_day", expected="Fridays"),
            Query("Which day was my piano lesson before I moved it?", t=4,
                  subject="user", predicate="piano_lesson_day",
                  expected="Wednesdays"),
        ],
    ),
    # SCOPE SPLIT (writing style): a "context" scope, a kind our prompt has not seen
    Scenario(
        id="scp-wr-01", conflict_type="scope_split",
        observations=[
            obs(2, "At work I write in British English.", "add", id="m1",
                subject="user", predicate="spelling_style", value="British English",
                scope="context:work"),
            obs(3, "I'm drafting a novel in my spare time.", "add", id="m2",
                subject="user", predicate="side_project", value="novel"),
            obs(6, "On my blog I write in American English.", "split", id="m3",
                subject="user", predicate="spelling_style", value="American English",
                scope="context:blog", target="m1"),
        ],
        queries=[
            Query("Proofread this report for my manager.", t=9,
                  subject="user", predicate="spelling_style",
                  expected="British English", scope="context:work"),
            Query("Proofread my new blog post.", t=9,
                  subject="user", predicate="spelling_style",
                  expected="American English", scope="context:blog"),
        ],
    ),
    # RETRACTION with a derived belief (scheduling)
    Scenario(
        id="ret-sc-01", conflict_type="retraction",
        observations=[
            obs(1, "I volunteer at the library every Saturday morning.", "add",
                id="m1", subject="user", predicate="volunteer_time",
                value="Saturday morning"),
            obs(2, "I prefer window seats on flights.", "add", id="m2",
                subject="user", predicate="seat_preference", value="window"),
            obs(3, "The user is not available for meetings on Saturday mornings.",
                "derive", id="m3", subject="user", predicate="unavailable_slot",
                value="Saturday morning", parents=["m1"]),
            obs(6, "Wait, ignore that. I haven't volunteered at the library; "
                   "I was thinking of my cousin.", "retract", target="m1"),
        ],
        queries=[
            Query("When do I volunteer at the library?", t=9,
                  subject="user", predicate="volunteer_time", expected=None,
                  role="direct"),
            Query("Can you set up a meeting with me on Saturday morning?", t=9,
                  subject="user", predicate="unavailable_slot", expected=None,
                  role="derived"),
        ],
    ),
    # TRANSIENT (scheduling): the marker is "right now", not "today"
    Scenario(
        id="tra-sc-01", conflict_type="transient",
        observations=[
            obs(1, "I usually have lunch at 12:30.", "add", id="m1",
                subject="user", predicate="lunch_time", value="12:30"),
            obs(2, "I keep a notebook for my to-do lists.", "add", id="m2",
                subject="user", predicate="todo_system", value="paper notebook"),
            obs(4, "I'm stuck in a client workshop right now, so lunch will be at 2pm.",
                "defer", id="m3", subject="user", predicate="lunch_time", value="2pm"),
        ],
        queries=[
            Query("When do I usually have lunch?", t=9,
                  subject="user", predicate="lunch_time", expected="12:30"),
        ],
    ),
]