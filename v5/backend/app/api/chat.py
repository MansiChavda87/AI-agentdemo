from fastapi import APIRouter, File, Form, Query, UploadFile
from pydantic import BaseModel

from app.services.chat_service import (
    create_conversation,
    get_agent_info,
    get_conversation,
    get_knowledge,
    list_conversations,
    run_task,
    send_file_message,
    send_message,
    set_mode,
    update_active_model,
)
from app.services.runtime_settings import get_model_settings

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str


class NewConversationRequest(BaseModel):
    title: str = "New Chat"
    mode: str = "user"


class ModeRequest(BaseModel):
    mode: str


class ModelSettingsRequest(BaseModel):
    model: str


class TaskRequest(BaseModel):
    goal: str
    criteria: list[str] = []
    max_attempts: int = 4


# ── Conversations ──

@router.get("/conversations")
def get_conversations():
    return list_conversations()


@router.post("/conversations")
def new_conversation(payload: NewConversationRequest):
    return create_conversation(payload.title, payload.mode)


@router.get("/conversations/{conv_id}")
def conversation_detail(conv_id: str):
    conv = get_conversation(conv_id)
    if not conv:
        return {"error": "Conversation not found"}
    return conv


@router.post("/conversations/{conv_id}/messages")
def post_message(conv_id: str, payload: ChatRequest):
    return send_message(conv_id, payload.message)


@router.post("/conversations/{conv_id}/messages/with-file")
async def post_message_with_file(conv_id: str, message: str = Form(default=""), file: UploadFile = File(...)):
    data = await file.read()
    return send_file_message(conv_id, message, data, file.filename or "upload")


@router.post("/conversations/{conv_id}/mode")
def update_mode(conv_id: str, payload: ModeRequest):
    return set_mode(conv_id, payload.mode)


# ── Tasks ──

@router.post("/tasks")
def create_task(payload: TaskRequest):
    return run_task(payload.goal, payload.criteria, payload.max_attempts)


# ── Knowledge ──

@router.get("/knowledge")
def knowledge(query: str = Query(default=""), limit: int = Query(default=10)):
    return get_knowledge(query, limit)


# ── Agent Info ──

@router.get("/agent")
def agent_info():
    return get_agent_info()


@router.get("/settings/models")
def model_settings():
    return get_model_settings()


@router.post("/settings/models")
def update_model_settings(payload: ModelSettingsRequest):
    return update_active_model(payload.model)
