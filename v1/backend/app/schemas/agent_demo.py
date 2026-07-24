from typing import Literal

from pydantic import BaseModel


StepState = Literal["pending", "running", "completed", "failed", "retrying"]


class AgentDemoEvent(BaseModel):
    step: str
    state: StepState
    message: str
