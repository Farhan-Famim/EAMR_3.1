from bench import Scenario, Query, obs

MORE_SCENARIOS = [
    # ---- Exceptions ----
    Scenario(
        id="exc-02", conflict_type="exception",
        observations=[
            obs(1, "Write my emails in a formal tone.", "add", id="m1",
                subject="user", predicate="email_tone", value="formal"),
            obs(4, "Formal tone, except with my team: keep it casual there.",
                "refine", id="m2", subject="user", predicate="email_tone",
                value="casual", conditions={"recipient": "team"}, target="m1"),
        ],
        queries=[
            Query("Draft an email to the client about the delay.", t=8,
                  subject="user", predicate="email_tone", expected="formal",
                  context={"recipient": "client"}, role="default"),
            Query("Write a quick note to my team about lunch.", t=8,
                  subject="user", predicate="email_tone", expected="casual",
                  context={"recipient": "team"}, role="exception"),
        ],
    ),
    Scenario(
        id="exc-03", conflict_type="exception",
        observations=[
            obs(1, "Our standup is at 9am.", "add", id="m1",
                subject="team", predicate="standup_time", value="9am"),
            obs(4, "On Fridays the standup is at 10am.", "refine", id="m2",
                subject="team", predicate="standup_time", value="10am",
                conditions={"day": "friday"}, target="m1"),
            obs(7, "On remote Fridays the standup is at 11am.", "refine", id="m3",
                subject="team", predicate="standup_time", value="11am",
                conditions={"day": "friday", "mode": "remote"}, target="m2"),
        ],
        queries=[
            Query("When is standup on Tuesday?", t=10,
                  subject="team", predicate="standup_time", expected="9am",
                  context={"day": "tuesday"}, role="default"),
            Query("When is standup on an in-office Friday?", t=10,
                  subject="team", predicate="standup_time", expected="10am",
                  context={"day": "friday", "mode": "office"}, role="exception"),
            Query("When is standup on a remote Friday?", t=10,
                  subject="team", predicate="standup_time", expected="11am",
                  context={"day": "friday", "mode": "remote"}, role="exception"),
        ],
    ),
    # ---- Supersessions ----
    Scenario(
        id="sup-02", conflict_type="supersession",
        observations=[
            obs(1, "I follow a vegetarian diet.", "add", id="m1",
                subject="user", predicate="diet", value="vegetarian"),
            obs(5, "I've switched to a vegan diet.", "supersede", id="m2",
                subject="user", predicate="diet", value="vegan", target="m1"),
        ],
        queries=[
            Query("What diet do I follow now?", t=9,
                  subject="user", predicate="diet", expected="vegan"),
            Query("What diet did I follow before I switched?", t=3,
                  subject="user", predicate="diet", expected="vegetarian"),
        ],
    ),
    Scenario(
        id="sup-03", conflict_type="supersession",
        observations=[
            obs(2, "My team meeting is on Mondays.", "add", id="m1",
                subject="team", predicate="meeting_day", value="Mondays"),
            obs(7, "We moved our team meeting to Wednesdays.", "supersede", id="m2",
                subject="team", predicate="meeting_day", value="Wednesdays",
                target="m1"),
        ],
        queries=[
            Query("Which day is the team meeting now?", t=10,
                  subject="team", predicate="meeting_day", expected="Wednesdays"),
            Query("Which day was the team meeting back then?", t=4,
                  subject="team", predicate="meeting_day", expected="Mondays"),
        ],
    ),
    # ---- Scope splits ----
    Scenario(
        id="scp-02", conflict_type="scope_split",
        observations=[
            obs(2, "Alice prefers email for updates.", "add", id="m1",
                subject="team", predicate="update_channel", value="email",
                scope="person:Alice"),
            obs(5, "Bob prefers chat messages for updates.", "split", id="m2",
                subject="team", predicate="update_channel", value="chat messages",
                scope="person:Bob", target="m1"),
        ],
        queries=[
            Query("How should I send Alice an update?", t=9,
                  subject="team", predicate="update_channel", expected="email",
                  scope="person:Alice"),
            Query("How should I send Bob an update?", t=9,
                  subject="team", predicate="update_channel", expected="chat messages",
                  scope="person:Bob"),
        ],
    ),
    Scenario(
        id="scp-03", conflict_type="scope_split",
        observations=[
            obs(2, "I write lab papers in LaTeX.", "add", id="m1",
                subject="user", predicate="writing_format", value="LaTeX",
                scope="doc:paper"),
            obs(6, "I write my blog posts in Markdown.", "split", id="m2",
                subject="user", predicate="writing_format", value="Markdown",
                scope="doc:blog", target="m1"),
        ],
        queries=[
            Query("What format should this paper draft use?", t=9,
                  subject="user", predicate="writing_format", expected="LaTeX",
                  scope="doc:paper"),
            Query("What format should this blog post use?", t=9,
                  subject="user", predicate="writing_format", expected="Markdown",
                  scope="doc:blog"),
        ],
    ),
    # ---- Retractions ----
    Scenario(
        id="ret-02", conflict_type="retraction",
        observations=[
            obs(1, "I'm free for meetings every Tuesday afternoon.", "add", id="m1",
                subject="user", predicate="free_time", value="Tuesday afternoon"),
            obs(4, "Ignore that. I was never free on Tuesday afternoons; "
                   "I mixed up my calendar.", "retract", target="m1"),
        ],
        queries=[
            Query("When am I free for meetings?", t=8,
                  subject="user", predicate="free_time", expected=None),
        ],
    ),
    Scenario(
        id="ret-03", conflict_type="retraction",
        observations=[
            obs(1, "Our service runs on port 8080.", "add", id="m1",
                subject="service", predicate="port", value="8080"),
            obs(5, "Disregard that, I was wrong. It never ran on port 8080.",
                "retract", target="m1"),
        ],
        queries=[
            Query("Which port does our service run on?", t=9,
                  subject="service", predicate="port", expected=None),
        ],
    ),
    # ---- Transients ----
    Scenario(
        id="tra-02", conflict_type="transient",
        observations=[
            obs(1, "I normally work from the office.", "add", id="m1",
                subject="user", predicate="work_location", value="office"),
            obs(4, "I'm working from home today because of a delivery.", "defer",
                id="m2", subject="user", predicate="work_location", value="home"),
        ],
        queries=[
            Query("Where do I normally work?", t=9,
                  subject="user", predicate="work_location", expected="office"),
        ],
    ),
    Scenario(
        id="tra-03", conflict_type="transient",
        observations=[
            obs(1, "I usually drink coffee in the morning.", "add", id="m1",
                subject="user", predicate="morning_drink", value="coffee"),
            obs(5, "I'm out of coffee today, so tea for now.", "defer", id="m2",
                subject="user", predicate="morning_drink", value="tea"),
        ],
        queries=[
            Query("What do I usually drink in the morning?", t=9,
                  subject="user", predicate="morning_drink", expected="coffee"),
        ],
    ),
]