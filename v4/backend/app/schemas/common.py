from datetime import datetime

from pydantic import BaseModel


class ErrorEnvelope(BaseModel):
    error: dict[str, str]


class WorkspaceResponse(BaseModel):
    id: int
    name: str
    path: str
    created_at: datetime

    model_config = {"from_attributes": True}
