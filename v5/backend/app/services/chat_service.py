"""Chat service — manages conversations, persists messages, uses the live agent."""

import uuid
from datetime import datetime, timezone
from typing import Any

from app.agents.agent import Agent
from app.agents.loop import run_dark_factory_loop

# In-memory storage (use DB in production)
conversations: dict[str, dict[str, Any]] = {}
agent = Agent()


def create_conversation(title: str = "New Chat") -> dict:
    conv_id = str(uuid.uuid4())[:8]
    conv = {
        "id": conv_id,
        "title": title,
        "messages": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    conversations[conv_id] = conv
    return conv


def list_conversations() -> list[dict]:
    return sorted(
        [{"id": c["id"], "title": c["title"], "message_count": len(c["messages"]), "updated_at": c["updated_at"]} for c in conversations.values()],
        key=lambda x: x["updated_at"],
        reverse=True,
    )


def get_conversation(conv_id: str) -> dict | None:
    return conversations.get(conv_id)


def send_message(conv_id: str, user_message: str) -> dict:
    conv = conversations.get(conv_id)
    if not conv:
        return {"error": "Conversation not found"}

    # Add user message
    user_msg = {"role": "user", "content": user_message, "timestamp": datetime.now(timezone.utc).isoformat()}
    conv["messages"].append(user_msg)
    conv["updated_at"] = datetime.now(timezone.utc).isoformat()

    # Build message history for the agent
    agent_messages = []
    for msg in conv["messages"]:
        if msg["role"] in ("user", "assistant"):
            agent_messages.append({"role": msg["role"], "content": msg["content"]})

    # Run the live agent
    try:
        response = agent.run(agent_messages)
    except Exception as e:
        response = f"I encountered an error: {e}"

    # Add assistant response
    assistant_msg = {"role": "assistant", "content": response, "timestamp": datetime.now(timezone.utc).isoformat()}
    conv["messages"].append(assistant_msg)
    conv["updated_at"] = datetime.now(timezone.utc).isoformat()

    # Auto-title based on first message
    if len(conv["messages"]) == 2 and conv["title"] == "New Chat":
        conv["title"] = user_message[:50] + ("..." if len(user_message) > 50 else "")

    return {"user_message": user_msg, "assistant_message": assistant_msg, "conversation_id": conv_id}


def run_task(task_goal: str, criteria: list[str] | None = None, max_attempts: int = 4) -> dict:
    """Run a structured task through the Dark Factory loop."""
    criteria = criteria or ["Answer is complete and addresses the task", "Answer provides evidence or reasoning"]
    return run_dark_factory_loop(task_goal, criteria, max_attempts=max_attempts)
