"""Chat service — conversations, file uploads, knowledge base, mode split."""

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from app.agents.agent import Agent
from app.agents.loop import run_dark_factory_loop
from app.agents.profiles import DEFAULT_PROFILE, PROFILES, get_profile
from app.knowledge import base as kb
from app.services.file_service import parse_file, save_upload
from app.services.runtime_settings import get_active_model, get_model_settings, set_active_model as set_runtime_active_model

conversations: dict[str, dict[str, Any]] = {}
agent = Agent()
mode_settings: dict[str, str] = {}


def _empty_usage() -> dict[str, int]:
    return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}


def _friendly_runtime_error(exc: Exception) -> dict[str, Any]:
    return {
        "category": "runtime",
        "title": "Application error",
        "summary": "The request failed inside the v5 app before a model response was completed.",
        "status_code": None,
        "error_type": None,
        "provider_code": None,
        "model": get_active_model(),
        "provider": "application",
        "message": str(exc),
        "suggestions": [
            "Retry the request once in case the failure was transient.",
            "Check the backend logs if this keeps happening.",
        ],
    }


def create_conversation(title: str = "New Chat", mode: str = DEFAULT_PROFILE) -> dict:
    mode = get_profile(mode).key
    conv_id = str(uuid.uuid4())[:8]
    conv = {
        "id": conv_id,
        "title": title,
        "messages": [],
        "mode": mode,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    conversations[conv_id] = conv
    mode_settings[conv_id] = mode
    return conv


def list_conversations() -> list[dict]:
    return sorted(
        [{"id": c["id"], "title": c["title"], "message_count": len(c["messages"]), "mode": c.get("mode", "user"), "updated_at": c["updated_at"]} for c in conversations.values()],
        key=lambda x: x["updated_at"],
        reverse=True,
    )


def get_conversation(conv_id: str) -> dict | None:
    conv = conversations.get(conv_id)
    if not conv:
        return None
    # Don't include raw file data in conversation history
    return conv


def set_mode(conv_id: str, mode: str) -> dict:
    if mode not in PROFILES:
        return {"error": f"Mode must be one of: {', '.join(PROFILES)}"}
    mode_settings[conv_id] = mode
    if conv_id in conversations:
        conversations[conv_id]["mode"] = mode
    return {"mode": mode, "conversation_id": conv_id}


def send_message(conv_id: str, user_message: str, file_path: str | None = None) -> dict:
    conv = conversations.get(conv_id)
    if not conv:
        return {"error": "Conversation not found"}

    mode = mode_settings.get(conv_id, DEFAULT_PROFILE)
    profile = get_profile(mode)
    image_data_url = None
    attachment: dict[str, Any] | None = None

    auto_title = ""
    if file_path:
        parsed = parse_file(file_path)
        auto_title = f"File: {parsed.get('filename', 'upload')}"

        if parsed.get("type") == "image":
            image_data_url = parsed["data_url"]
            attachment = {
                "type": "image",
                "name": parsed["filename"],
                "mime": parsed.get("mime", ""),
                "data_url": parsed["data_url"],
            }
            file_context = f"[Uploaded image: {parsed['filename']}]"
        elif parsed.get("type") == "text" and "error" not in parsed:
            attachment = {
                "type": "file",
                "name": parsed["filename"],
            }
            file_context = f"[Uploaded file: {parsed['filename']}]\n\nContent:\n{parsed['content'][:50000]}"
        else:
            attachment = {
                "type": "file",
                "name": parsed.get("filename", "unknown"),
            }
            file_context = f"[File: {parsed.get('filename', 'unknown')}] Error: {parsed.get('error', 'unknown')}"

        user_message = f"{user_message}\n\n{file_context}" if user_message.strip() else file_context

    # Store user message
    user_msg = {
        "role": "user",
        "content": user_message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "has_file": bool(file_path),
        "attachment": attachment,
    }
    conv["messages"].append(user_msg)
    conv["updated_at"] = datetime.now(timezone.utc).isoformat()

    # Build agent history
    agent_messages = []
    for msg in conv["messages"]:
        if msg["role"] in ("user", "assistant"):
            agent_messages.append({"role": msg["role"], "content": msg["content"]})

    # Run agent
    tool_trace: list[dict] = []
    usage = _empty_usage()
    active_model = get_active_model()
    provider_status: dict[str, Any] | None = None
    diagnostic: dict[str, Any] | None = None
    try:
        if profile.show_trace:
            agent_result = agent.run_with_trace(agent_messages, image_data_url=image_data_url, profile=profile.key, model=active_model)
            response = agent_result.get("content", "")
            tool_trace = agent_result.get("tool_trace", [])
            usage = agent_result.get("usage", _empty_usage())
            provider_status = agent_result.get("provider_status")
            diagnostic = agent_result.get("diagnostic")
        else:
            agent_result = agent.run_with_trace(agent_messages, image_data_url=image_data_url, profile=profile.key, model=active_model)
            response = agent_result.get("content", "")
            usage = agent_result.get("usage", _empty_usage())
            provider_status = agent_result.get("provider_status")
            diagnostic = agent_result.get("diagnostic")
    except Exception as e:
        response = f"I encountered an error: {e}"
        diagnostic = _friendly_runtime_error(e)

    # Store assistant response
    assistant_msg = {
        "role": "assistant",
        "content": response,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "has_file": False,
        "attachment": None,
        "usage": usage,
        "provider_status": provider_status,
        "diagnostic": diagnostic,
    }
    conv["messages"].append(assistant_msg)
    conv["updated_at"] = datetime.now(timezone.utc).isoformat()

    if len(conv["messages"]) == 2 and conv["title"] == "New Chat":
        conv["title"] = auto_title or (user_message[:50] + ("..." if len(user_message) > 50 else ""))

    if len(conv["messages"]) >= 5 and len(conv["messages"]) % 2 == 0:
        _auto_summarize(conv)

    result: dict[str, Any] = {
        "user_message": user_msg,
        "assistant_message": assistant_msg,
        "conversation_id": conv_id,
        "mode": mode,
        "usage": usage,
        "model": active_model,
        "provider_status": provider_status,
    }
    if profile.show_trace:
        result["tool_trace"] = tool_trace
        result["tools_available"] = agent.get_tool_list()
        result["profile"] = {"key": profile.key, "label": profile.label}

    return result


def send_file_message(conv_id: str, message: str, file_data: bytes, filename: str) -> dict:
    """Handle a message with file attachment."""
    file_path = save_upload(file_data, filename)
    return send_message(conv_id, message, file_path=file_path)


def _auto_summarize(conv: dict) -> None:
    recent = conv["messages"][-4:]
    text = "\n".join(f"{m['role']}: {str(m.get('content', ''))[:200]}" for m in recent)
    kb.store_fact(topic=conv["title"][:100], content=f"Summary: {text[:500]}", source="chat")
    kb.summarize_conversation(conversation_id=conv["id"], title=conv["title"], summary=text[:500])


def run_task(task_goal: str, criteria: list[str] | None = None, max_attempts: int = 4) -> dict:
    criteria = criteria or ["Answer is complete", "Answer provides evidence"]
    return run_dark_factory_loop(task_goal, criteria, model=get_active_model(), max_attempts=max_attempts)


def get_knowledge(query: str = "", limit: int = 10) -> list[dict]:
    if query:
        return kb.search_knowledge(query, limit=limit)
    return [{"topic": t} for t in kb.get_all_topics()]


def get_agent_info() -> dict:
    profiles = [{"key": p.key, "label": p.label, "show_trace": p.show_trace} for p in PROFILES.values()]
    return {
        "tools": agent.get_tool_list(),
        "mode": "mixed" if mode_settings else DEFAULT_PROFILE,
        "version": "5.1.0",
        "profiles": profiles,
        "model_settings": get_model_settings(),
    }


def update_active_model(model: str) -> dict[str, Any]:
    return set_runtime_active_model(model)
