from dataclasses import dataclass, field


@dataclass
class AgentLoopState:
    goal: str
    attempt: int = 0
    max_attempts: int = 4
    files_inspected: list[str] = field(default_factory=list)
    files_changed: list[str] = field(default_factory=list)
    failures: list[dict[str, str]] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    last_output: str = ""
