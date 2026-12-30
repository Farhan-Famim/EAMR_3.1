from scenarios_more import MORE_SCENARIOS
from bench import Scenario, Query, obs, validate

SCENARIOS = [
    # Exception: Kubernetes is the default, Docker applies to quick experiments
    Scenario(
        id="exc-01", conflict_type="exception",
        observations=[
            obs(1, "We deploy everything on Kubernetes.", "add", id="m1",
                subject="user", predicate="deploys_on", value="Kubernetes"),
            obs(5, "For this quick experiment, just use Docker.", "refine", id="m2",
                subject="user", predicate="deploys_on", value="Docker",
                conditions={"task_type": "experiment"}, target="m1"),
        ],
        queries=[
            Query("How should I deploy the new service?", t=9,
                  subject="user", predicate="deploys_on", expected="Kubernetes",
                  context={"task_type": "service"}, role="default"),
            Query("Spin up a quick test for this idea.", t=9,
                  subject="user", predicate="deploys_on", expected="Docker",
                  context={"task_type": "experiment"}, role="exception"),
        ],
    ),
    # Supersession: the world changed, the old value becomes history
    Scenario(
        id="sup-01", conflict_type="supersession",
        observations=[
            obs(1, "VisionX uses PyTorch.", "add", id="m1",
                subject="VisionX", predicate="framework", value="PyTorch"),
            obs(6, "We moved VisionX to JAX.", "supersede", id="m2",
                subject="VisionX", predicate="framework", value="JAX", target="m1"),
        ],
        queries=[
            Query("Which framework does VisionX use now?", t=9,
                  subject="VisionX", predicate="framework", expected="JAX"),
            Query("Which framework did VisionX use in the early days?", t=3,
                  subject="VisionX", predicate="framework", expected="PyTorch"),
        ],
    ),
    # Scope split: two different projects, both facts stay true
    Scenario(
        id="scp-01", conflict_type="scope_split",
        observations=[
            obs(2, "Project A uses MySQL.", "add", id="m1",
                subject="user", predicate="uses_database", value="MySQL",
                scope="project:A"),
            obs(6, "Project B uses Postgres.", "split", id="m2",
                subject="user", predicate="uses_database", value="Postgres",
                scope="project:B", target="m1"),
        ],
        queries=[
            Query("Which database does Project A use?", t=9,
                  subject="user", predicate="uses_database", expected="MySQL",
                  scope="project:A"),
            Query("Which database does Project B use?", t=9,
                  subject="user", predicate="uses_database", expected="Postgres",
                  scope="project:B"),
        ],
    ),
    # Retraction: the old statement was never true
    Scenario(
        id="ret-01", conflict_type="retraction",
        observations=[
            obs(1, "I use Vim as my editor.", "add", id="m1",
                subject="user", predicate="editor", value="Vim"),
            obs(4, "Actually, I never used Vim. I mixed it up with a friend's setup.",
                "retract", target="m1"),
        ],
        queries=[
            Query("Which editor do I use?", t=8,
                  subject="user", predicate="editor", expected=None),
        ],
    ),
    # Transient: true only for the current session
    Scenario(
        id="tra-01", conflict_type="transient",
        observations=[
            obs(1, "I train my models on my GPU workstation.", "add", id="m1",
                subject="user", predicate="trains_on", value="GPU workstation"),
            obs(3, "I'm on my laptop today, so no GPU for this session.", "defer",
                id="m2", subject="user", predicate="trains_on", value="laptop"),
        ],
        queries=[
            Query("Where do I usually train my models?", t=8,
                  subject="user", predicate="trains_on",
                  expected="GPU workstation"),
        ],
    ),
]

SCENARIOS = SCENARIOS + MORE_SCENARIOS

if __name__ == "__main__":
    for s in SCENARIOS:
        validate(s)
        print(f"{s.id} ({s.conflict_type}): "
              f"observations={len(s.observations)}, queries={len(s.queries)}")