"""Chat service — conversations with user/developer mode and knowledge base."""

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from app.agents.agent import Agent
from app.agents.loop import run_dark_factory_loop
from app.knowledge import base as kb

# In-memory storage
conversations: dict[str, dict[str, Any]] = {}
agent = Agent()

# Mode settings per conversation
mode_settings: dict[str, str] = {}  # conv_id → "user" | "developer"


def create_conversation(title: str = "New Chat", mode: str = "user") -> dict:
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
        [
            {
                "id": c["id"],
                "title": c["title"],
                "message_count": len(c["messages"]),
                "mode": c.get("mode", "user"),
                "updated_at": c["updated_at"],
            }
            for c in conversations.values()
        ],
        key=lambda x: x["updated_at"],
        reverse=True,
    )


def get_conversation(conv_id: str) -> dict | None:
    return conversations.get(conv_id)


def set_mode(conv_id: str, mode: str) -> dict:
    if mode not in ("user", "developer"):
        return {"error": "Mode must be 'user' or 'developer'"}
    mode_settings[conv_id] = mode
    if conv_id in conversations:
        conversations[conv_id]["mode"] = mode
    return {"mode": mode, "conversation_id": conv_id}


def send_message(conv_id: str, user_message: str) -> dict:
    conv = conversations.get(conv_id)
    if not conv:
        return {"error": "Conversation not found"}

    mode = mode_settings.get(conv_id, "user")

    # Store user message
    user_msg = {"role": "user", "content": user_message, "timestamp": datetime.now(timezone.utc).isoformat()}
    conv["messages"].append(user_msg)
    conv["updated_at"] = datetime.now(timezone.utc).isoformat()

    # Build message history for agent
    agent_messages = []
    for msg in conv["messages"]:
        if msg["role"] in ("user", "assistant"):
            agent_messages.append({"role": msg["role"], "content": msg["content"]})

    # Run the live agent
    tool_trace: list[dict] = []
    try:
        if mode == "developer":
            agent_result = agent.run_with_trace(agent_messages)
            response = agent_result.get("content", "")
            tool_trace = agent_result.get("tool_trace", [])
        else:
            response = agent.run(agent_messages)
    except Exception as e:
        response = f"I encountered an error: {e}"

    # Store assistant response
    assistant_msg = {"role": "assistant", "content": response, "timestamp": datetime.now(timezone.utc).isoformat()}
    conv["messages"].append(assistant_msg)
    conv["updated_at"] = datetime.now(timezone.utc).isoformat()

    # Auto-title based on first user message
    if len(conv["messages"]) == 2 and conv["title"] == "New Chat":
        conv["title"] = user_message[:50] + ("..." if len(user_message) > 50 else "")

    # Auto-summarize into knowledge base every 5 messages
    if len(conv["messages"]) >= 5 and len(conv["messages"]) % 2 == 0:
        _auto_summarize(conv)

    # Developer mode: include tool trace
    result = {"user_message": user_msg, "assistant_message": assistant_msg, "conversation_id": conv_id, "mode": mode}
    if mode == "developer":
        result["tool_trace"] = tool_trace
        result["tools_available"] = agent.get_tool_list()

    return result


def _auto_summarize(conv: dict) -> None:
    """Summarize recent conversation into knowledge base."""
    recent = conv["messages"][-4:]
    text = "\n".join(f"{m['role']}: {m['content'][:200]}" for m in recent)
    kb.store_fact(
        topic=conv["title"][:100],
        content=f"Conversation summary: {text[:500]}",
        source="chat",
    )
    kb.summarize_conversation(
        conversation_id=conv["id"],
        title=conv["title"],
        summary=text[:500],
    )


def run_task(task_goal: str, criteria: list[str] | None = None, max_attempts: int = 4) -> dict:
    criteria = criteria or ["Answer is complete and addresses the task", "Answer provides evidence or reasoning"]
    return run_dark_factory_loop(task_goal, criteria, max_attempts=max_attempts)


def get_knowledge(query: str = "", limit: int = 10) -> list[dict]:
    if query:
        return kb.search_knowledge(query, limit=limit)
    topics = kb.get_all_topics()
    return [{"topic": t} for t in topics]


def get_agent_info() -> dict:
    return {
        "tools": agent.get_tool_list(),
        "mode": "user" if not mode_settings else "mixed",
        "version": "5.0.0",
    }
