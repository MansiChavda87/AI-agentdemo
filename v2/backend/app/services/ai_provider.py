from abc import ABC, abstractmethod


class AIProvider(ABC):
    @abstractmethod
    def generate_plan(self, task_request: str, fallback: dict[str, str]) -> dict[str, str]:
        raise NotImplementedError
