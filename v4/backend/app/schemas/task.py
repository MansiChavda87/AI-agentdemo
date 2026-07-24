from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


TaskStatus = Literal["draft", "running", "paused", "waiting_for_human", "completed", "blocked", "failed", "stopped"]
StageStatus = Literal["pending", "running", "passed", "failed", "retrying", "blocked", "skipped", "waiting_for_human", "approved", "rejected"]


class WorkspaceCreateRequest(BaseModel):
    name: str = Field(min_length=1)
    path: str = Field(min_length=1)


class TaskCreateRequest(BaseModel):
    workspace_id: int
    title: str = Field(min_length=1)
    request: str = Field(min_length=1)
    model_name: str = "qwen3:8b"
    max_attempts: int = Field(default=4, ge=1, le=10)
    execution_mode: str = "safe"
    requires_human_approval: bool = True
    allowed_files: list[str] = Field(default_factory=list)
    allowed_tools: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    time_limit_seconds: int | None = Field(default=None, ge=1)
    token_limit: int | None = Field(default=None, ge=1)
    notes: str | None = None
    browser_qa_required: bool = False
    review_required: bool = True
    task_type: str = "generic"


class TaskPatchRequest(BaseModel):
    title: str | None = None
    request: str | None = None
    notes: str | None = None
    requires_human_approval: bool | None = None


class TaskResponse(BaseModel):
    id: int
    workspace_id: int
    title: str
    request: str
    status: str
    current_stage: str
    max_attempts: int
    current_attempt: int
    model_name: str
    requires_human_approval: bool
    task_type: str
    final_output: str | None
    final_report: str | None
    blocker_report: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class TaskPlanResponse(BaseModel):
    goal: str
    scope: str
    risks: str
    verification: str
    stop_condition: str


class EventResponse(BaseModel):
    id: int
    task_id: int
    attempt_id: int | None
    event_type: str
    stage: str
    status: str
    message: str
    tool_name: str | None
    tool_input: str | None
    tool_output: str | None
    observation: str | None
    evidence: str | None
    duration_ms: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class CriterionResponse(BaseModel):
    id: int
    title: str
    status: str
    evidence: str | None
    required_change: str | None
    last_attempt: int

    model_config = {"from_attributes": True}


class TaskFileResponse(BaseModel):
    id: int
    file_path: str
    action: str
    content_before: str | None
    content_after: str | None
    attempt_number: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PromptRevisionResponse(BaseModel):
    id: int
    stage: str
    version: int
    attempt_number: int
    reason: str | None
    prompt_text: str
    created_at: datetime


class HumanDecisionRequest(BaseModel):
    reason: str | None = None


class TaskFollowUpRequest(BaseModel):
    message: str = Field(min_length=1)


class StateResponse(BaseModel):
    goal: str
    status: str
    current_stage: str
    attempt: int
    max_attempts: int
    files_inspected: list[str]
    files_changed: list[str]
    failures: list[dict[str, str]]
    evidence: list[str]


class SearchResultItem(BaseModel):
    category: str
    task_id: int
    title: str
    snippet: str
    match_field: str


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResultItem]


class ModelInfoResponse(BaseModel):
    model: str
    provider: str
    ollama_available: bool


class DemoSummaryResponse(BaseModel):
    task_id: int
    title: str
    status: str
    current_stage: str
    request: str


class ConversationMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
