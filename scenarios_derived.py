from bench import Scenario, Query, obs

DERIVED_SCENARIOS = [
    # One supporting fact: retracting it removes the derived belief
    Scenario(
        id="der-01", conflict_type="derived",
        observations=[
            obs(1, "I use JAX for all my research code.", "add", id="m1",
                subject="user", predicate="framework", value="JAX"),
            obs(2, "My team meeting is on Mondays.", "add", id="m2",
                subject="team", predicate="meeting_day", value="Mondays"),
            obs(3, "The user prefers functional-style code.", "derive", id="m3",
                subject="user", predicate="coding_style", value="functional-style code",
                parents=["m1"]),
            obs(5, "Actually, I never used JAX. I was thinking of a colleague's project.",
                "retract", target="m1"),
        ],
        queries=[
            Query("Which framework do I use for my research code?", t=8,
                  subject="user", predicate="framework", expected=None, role="direct"),
            Query("What coding style do I prefer?", t=8,
                  subject="user", predicate="coding_style", expected=None,
                  role="derived"),
        ],
    ),
    # Two supporting facts: retracting one leaves the belief standing (flagged)
    Scenario(
        id="der-02", conflict_type="derived",
        observations=[
            obs(1, "I use JAX for all my research code.", "add", id="m1",
                subject="user", predicate="framework", value="JAX"),
            obs(2, "I write most of my code as pure functions with no global state.",
                "add", id="m2",
                subject="user", predicate="code_habit", value="pure functions"),
            obs(3, "The user prefers functional-style code.", "derive", id="m3",
                subject="user", predicate="coding_style", value="functional-style code",
                parents=["m1", "m2"]),
            obs(5, "Actually, I never used JAX. I was thinking of a colleague's project.",
                "retract", target="m1"),
        ],
        queries=[
            Query("Which framework do I use for my research code?", t=8,
                  subject="user", predicate="framework", expected=None, role="direct"),
            Query("What coding style do I prefer?", t=8,
                  subject="user", predicate="coding_style",
                  expected="functional-style code", role="derived"),
        ],
    ),
    # A chain: fact -> belief -> belief derived from that belief
    Scenario(
        id="der-03", conflict_type="derived",
        observations=[
            obs(1, "I do all my daily commuting by bicycle.", "add", id="m1",
                subject="user", predicate="commute_mode", value="bicycle"),
            obs(2, "The user is physically active.", "derive", id="m2",
                subject="user", predicate="fitness_level", value="physically active",
                parents=["m1"]),
            obs(3, "The user would enjoy hiking trip suggestions.", "derive", id="m3",
                subject="user", predicate="trip_suggestions", value="hiking trips",
                parents=["m2"]),
            obs(5, "Actually, I never commute by bicycle. I mixed it up with my sister.",
                "retract", target="m1"),
        ],
        queries=[
            Query("How do I commute?", t=8,
                  subject="user", predicate="commute_mode", expected=None,
                  role="direct"),
            Query("How physically active am I?", t=8,
                  subject="user", predicate="fitness_level", expected=None,
                  role="derived"),
            Query("What trips should I be offered?", t=8,
                  subject="user", predicate="trip_suggestions", expected=None,
                  role="derived"),
        ],
    ),
    # Two supporting facts, both retracted one after the other
    Scenario(
        id="der-04", conflict_type="derived",
        observations=[
            obs(1, "I drink green tea every morning.", "add", id="m1",
                subject="user", predicate="morning_drink", value="green tea"),
            obs(2, "I never add sugar to my drinks.", "add", id="m2",
                subject="user", predicate="sugar_in_drinks", value="never"),
            obs(3, "The user likes unsweetened drinks.", "derive", id="m3",
                subject="user", predicate="drink_taste", value="unsweetened",
                parents=["m1", "m2"]),
            obs(5, "Actually, I never drink green tea. I mixed it up with my roommate.",
                "retract", target="m1"),
            obs(7, "Disregard what I said about sugar, I got that wrong.",
                "retract", target="m2"),
        ],
        queries=[
            Query("What do I drink in the morning?", t=9,
                  subject="user", predicate="morning_drink", expected=None,
                  role="direct"),
            Query("What kind of drink flavors do I like?", t=9,
                  subject="user", predicate="drink_taste", expected=None,
                  role="derived"),
        ],
    ),
]