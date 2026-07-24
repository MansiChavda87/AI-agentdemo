from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import WorkspaceResponse
from app.schemas.task import (
    ConversationMessageResponse,
    EventResponse,
    HumanDecisionRequest,
    PromptRevisionResponse,
    StateResponse,
    TaskCreateRequest,
    TaskFileResponse,
    TaskFollowUpRequest,
    TaskPatchRequest,
    TaskPlanResponse,
    TaskResponse,
    WorkspaceCreateRequest,
)
from app.services.task_service import (
    approve_task,
    continue_task_conversation,
    create_plan,
    create_task,
    create_workspace,
    delete_task,
    get_evidence,
    get_files,
    get_prompt_revisions,
    get_state,
    list_conversation_messages,
    list_events,
    list_tasks,
    list_workspaces,
    patch_task,
    reject_task,
    request_changes,
    retry_task,
    start_task,
    stop_task,
    stream_task_events,
)


router = APIRouter(prefix="/api", tags=["tasks"])


@router.get("/workspaces", response_model=list[WorkspaceResponse])
def get_workspaces(db: Session = Depends(get_db)) -> list[WorkspaceResponse]:
    return list_workspaces(db)


@router.post("/workspaces", response_model=WorkspaceResponse)
def post_workspace(payload: WorkspaceCreateRequest, db: Session = Depends(get_db)) -> WorkspaceResponse:
    return create_workspace(db, payload)


@router.get("/tasks", response_model=list[TaskResponse])
def get_tasks(db: Session = Depends(get_db)) -> list[TaskResponse]:
    return list_tasks(db)


@router.post("/tasks", response_model=TaskResponse)
def post_task(payload: TaskCreateRequest, db: Session = Depends(get_db)) -> TaskResponse:
    return create_task(db, payload)


@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)) -> TaskResponse:
    return patch_task(db, task_id, TaskPatchRequest())


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, payload: TaskPatchRequest, db: Session = Depends(get_db)) -> TaskResponse:
    return patch_task(db, task_id, payload)


@router.delete("/tasks/{task_id}")
def remove_task(task_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    delete_task(db, task_id)
    return {"status": "deleted"}


@router.post("/tasks/{task_id}/plan", response_model=TaskPlanResponse)
def post_plan(task_id: int, db: Session = Depends(get_db)) -> TaskPlanResponse:
    return create_plan(db, task_id)


@router.post("/tasks/{task_id}/start", response_model=TaskResponse)
def post_start(task_id: int, db: Session = Depends(get_db)) -> TaskResponse:
    return start_task(task_id, db)


@router.post("/tasks/{task_id}/pause", response_model=TaskResponse)
def post_pause(task_id: int, db: Session = Depends(get_db)) -> TaskResponse:
    return stop_task(db, task_id, "paused")


@router.post("/tasks/{task_id}/resume", response_model=TaskResponse)
def post_resume(task_id: int, db: Session = Depends(get_db)) -> TaskResponse:
    return start_task(task_id, db)


@router.post("/tasks/{task_id}/stop", response_model=TaskResponse)
def post_stop(task_id: int, db: Session = Depends(get_db)) -> TaskResponse:
    return stop_task(db, task_id, "stopped")


@router.post("/tasks/{task_id}/retry", response_model=TaskResponse)
def post_retry(task_id: int, db: Session = Depends(get_db)) -> TaskResponse:
    return retry_task(db, task_id)


@router.get("/tasks/{task_id}/events", response_model=list[EventResponse])
def get_events(task_id: int, db: Session = Depends(get_db)) -> list[EventResponse]:
    return list_events(db, task_id)


@router.get("/tasks/{task_id}/stream")
def get_stream(task_id: int, db: Session = Depends(get_db)) -> StreamingResponse:
    return StreamingResponse(stream_task_events(db, task_id), media_type="text/event-stream")


@router.get("/tasks/{task_id}/state", response_model=StateResponse)
def task_state(task_id: int, db: Session = Depends(get_db)) -> StateResponse:
    return get_state(db, task_id)


@router.get("/tasks/{task_id}/evidence")
def task_evidence(task_id: int, db: Session = Depends(get_db)) -> dict[str, list[str]]:
    return {"items": get_evidence(db, task_id)}


@router.get("/tasks/{task_id}/files", response_model=list[TaskFileResponse])
def task_files(task_id: int, db: Session = Depends(get_db)) -> list[TaskFileResponse]:
    return get_files(db, task_id)


@router.get("/tasks/{task_id}/prompts", response_model=list[PromptRevisionResponse])
def task_prompts(task_id: int, db: Session = Depends(get_db)) -> list[PromptRevisionResponse]:
    return get_prompt_revisions(db, task_id)


@router.get("/tasks/{task_id}/conversation", response_model=list[ConversationMessageResponse])
def task_conversation(task_id: int, db: Session = Depends(get_db)) -> list[ConversationMessageResponse]:
    return list_conversation_messages(db, task_id)


@router.post("/tasks/{task_id}/conversation", response_model=list[ConversationMessageResponse])
def post_task_conversation(task_id: int, payload: TaskFollowUpRequest, db: Session = Depends(get_db)) -> list[ConversationMessageResponse]:
    return continue_task_conversation(db, task_id, payload.message)


@router.post("/tasks/{task_id}/approve", response_model=TaskResponse)
def post_approve(task_id: int, payload: HumanDecisionRequest, db: Session = Depends(get_db)) -> TaskResponse:
    return approve_task(db, task_id, payload.reason)


@router.post("/tasks/{task_id}/reject", response_model=TaskResponse)
def post_reject(task_id: int, payload: HumanDecisionRequest, db: Session = Depends(get_db)) -> TaskResponse:
    return reject_task(db, task_id, payload.reason)


@router.post("/tasks/{task_id}/request-changes", response_model=TaskResponse)
def post_request_changes(task_id: int, payload: HumanDecisionRequest, db: Session = Depends(get_db)) -> TaskResponse:
    return request_changes(db, task_id, payload.reason)
