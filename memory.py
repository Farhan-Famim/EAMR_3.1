from dataclasses import dataclass, field


@dataclass
class Memory:
    id: str
    subject: str
    predicate: str
    value: str
    claim: str
    conditions: dict[str, str] = field(default_factory=dict)
    scope: str = "global"
    valid_from: int = 0
    valid_until: int | None = None  # None means "still valid"
    evidence: list[str] = field(default_factory=list)
    media: list[str] = field(default_factory=list)
    parents: list[str] = field(default_factory=list)
    recorded_at: int = 0
    retracted: bool = False  # True if the claim was never actually true
    flagged: bool = False    # a parent was retracted but other support remains

    def is_default(self) -> bool:
        """A default rule has no conditions."""
        return not self.conditions

    def is_valid_at(self, t: int) -> bool:
        """True if time t falls inside [valid_from, valid_until)."""
        if self.retracted:
            return False
        if t < self.valid_from:
            return False
        return self.valid_until is None or t < self.valid_until


if __name__ == "__main__":
    k8s = Memory(
        id="m1", subject="user", predicate="deploys_on", value="Kubernetes",
        claim="We deploy everything on Kubernetes.",
        valid_from=1, recorded_at=1,
        evidence=["Session 1: We deploy everything on Kubernetes."],
    )
    docker = Memory(
        id="m2", subject="user", predicate="deploys_on", value="Docker",
        claim="For this quick experiment, just use Docker.",
        conditions={"task_type": "experiment"},
        valid_from=5, recorded_at=5,
        evidence=["Session 5: For this quick experiment, just use Docker."],
    )
    for m in (k8s, docker):
        kind = "default" if m.is_default() else m.conditions
        print(m.id, m.value, kind, "| valid at t=9:", m.is_valid_at(9))