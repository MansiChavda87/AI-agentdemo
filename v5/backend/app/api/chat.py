from fastapi import APIRouter
from pydantic import BaseModel

from app.services.chat_service import create_conversation, get_conversation, list_conversations, run_task, send_message

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str


class NewConversationRequest(BaseModel):
    title: str = "New Chat"


class TaskRequest(BaseModel):
    goal: str
    criteria: list[str] = []
    max_attempts: int = 4


@router.get("/conversations")
def get_conversations():
    return list_conversations()


@router.post("/conversations")
def new_conversation(payload: NewConversationRequest):
    return create_conversation(payload.title)


@router.get("/conversations/{conv_id}")
def conversation_detail(conv_id: str):
    conv = get_conversation(conv_id)
    if not conv:
        return {"error": "Conversation not found"}
    return conv


@router.post("/conversations/{conv_id}/messages")
def post_message(conv_id: str, payload: ChatRequest):
    return send_message(conv_id, payload.message)


@router.post("/tasks")
def create_task(payload: TaskRequest):
    return run_task(payload.goal, payload.criteria, payload.max_attempts)
