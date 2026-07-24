import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
from openai import OpenAI
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.agents.events import record_event
from app.core.config import get_settings
from app.database.base import Base
from app.database.session import engine
from app.models.agent_models import Task, TaskConversationMessage, Workspace
from app.repositories.task_repository import get_task_or_404
from app.services.support_agent_service import SupportAgentService
from app.services.tool_service import ToolService
from app.services.web_search_service import WebSearchService, build_research_output


@dataclass
class FileInstruction:
    action: str
    path: str | None = None
    content: str | None = None


class FollowUpService:
    def __init__(
        self,
        tool_service: ToolService,
        support_agent_service: SupportAgentService,
        web_search_service: WebSearchService | None = None,
    ) -> None:
        self.settings = get_settings()
        self.tool_service = tool_service
        self.support_agent_service = support_agent_service
        self.web_search_service = web_search_service or WebSearchService()

    def _ensure_conversation_storage(self) -> None:
        Base.metadata.create_all(bind=engine, tables=[TaskConversationMessage.__table__])

    def _effective_api_key(self) -> str | None:
        return (
            self.settings.openai_api_key
            or os.environ.get("OPENAI_API_KEY")
            or self.settings.openrouter_api_key
            or os.environ.get("OPENROUTER_API_KEY")
        )

    def _openai_base_url(self) -> str | None:
        if self.settings.openai_api_key or os.environ.get("OPENAI_API_KEY"):
            return self.settings.openai_base_url or os.environ.get("OPENAI_BASE_URL")
        if self.settings.openrouter_api_key or os.environ.get("OPENROUTER_API_KEY"):
            return self.settings.openai_base_url or os.environ.get("OPENAI_BASE_URL") or self.settings.openrouter_base_url
        return None

    def _conversation_history(self, task: Task) -> list[dict[str, str]]:
        history: list[dict[str, str]] = []
        seed_answer = task.final_output or task.blocker_report
        if seed_answer:
            history.append({"role": "assistant", "content": seed_answer})
        for message in sorted(task.conversation_messages, key=lambda item: item.created_at):
            history.append({"role": message.role, "content": message.content})
        return history

    def _follow_up_prompt(self, task: Task, history: list[dict[str, str]], user_message: str) -> str:
        history_lines = []
        for entry in history[-10:]:
            history_lines.append(f"{entry['role'].upper()}: {entry['content']}")
        history_block = "\n\n".join(history_lines) if history_lines else "ASSISTANT: No prior answer stored."
        return (
            "You are continuing the same task as an in-product follow-up chat, like ChatGPT continuing an answer.\n"
            "Use the existing answer and the user's follow-up request.\n"
            "If the user asks for a rewrite, rewrite directly instead of explaining what you would do.\n"
            "Keep the answer focused, helpful, and conversational.\n\n"
            f"Task title: {task.title}\n"
            f"Original request: {task.request}\n"
            f"Task type: {task.task_type}\n\n"
            f"Conversation so far:\n{history_block}\n\n"
            f"Latest user follow-up:\nUSER: {user_message}\n\n"
            "Return only the assistant reply."
        )

    def _generate_with_openai(self, task: Task, history: list[dict[str, str]], user_message: str) -> str | None:
        api_key = self._effective_api_key()
        if not api_key:
            return None
        headers = None
        if self.settings.openrouter_api_key or os.environ.get("OPENROUTER_API_KEY"):
            headers = {
                "HTTP-Referer": "http://localhost:5173",
                "X-Title": self.settings.app_name,
            }
        client = OpenAI(api_key=api_key, base_url=self._openai_base_url(), default_headers=headers)
        response = client.chat.completions.create(
            model=task.model_name or self.settings.openai_agent_model,
            messages=[
                {"role": "system", "content": "Continue the existing task as a chat-style follow-up."},
                {"role": "user", "content": self._follow_up_prompt(task, history, user_message)},
            ],
        )
        return (response.choices[0].message.content or "").strip()

    def _generate_with_ollama(self, task: Task, history: list[dict[str, str]], user_message: str) -> str | None:
        prompt = self._follow_up_prompt(task, history, user_message)
        try:
            with httpx.Client(base_url=self.settings.ollama_base_url, timeout=self.settings.ollama_timeout_seconds) as client:
                response = client.post(
                    "/api/generate",
                    json={"model": self.settings.ollama_model, "prompt": prompt, "stream": False},
                )
                response.raise_for_status()
                text = (response.json().get("response") or "").strip()
                return text or None
        except Exception:
            return None

    def _deterministic_fallback(self, task: Task, history: list[dict[str, str]], user_message: str) -> str:
        latest_answer = next((entry["content"] for entry in reversed(history) if entry["role"] == "assistant"), task.final_output or "")
        lower = user_message.lower()
        if "rewrite" in lower or "rephrase" in lower:
            return f"Here is a cleaner rewrite:\n\n{latest_answer}".strip()
        if "short" in lower or "shorter" in lower or "brief" in lower:
            lines = [line.strip() for line in latest_answer.splitlines() if line.strip()]
            compact = " ".join(lines)
            return compact[:500].strip() or "I need a connected model provider to shorten the answer further."
        return (
            f"I kept this as the same task thread. Based on the current answer, here is the follow-up response:\n\n{latest_answer}"
            if latest_answer
            else "I need a connected model provider to continue this task conversationally."
        )

    def _is_support_domain_follow_up(self, task: Task, user_message: str) -> bool:
        combined = user_message.lower()
        support_terms = {
            "support",
            "order",
            "refund",
            "delivery",
            "shipment",
            "shipping",
            "faq",
            "policy",
            "customer",
            "return",
            "track",
            "status",
            "location",
            "cancel",
            "cancellation",
            "exchange",
            "replace",
            "warranty",
            "billing",
            "payment",
            "address",
            "package",
        }
        if re.search(r"\bord-\d{4}\b", combined, flags=re.I):
            return True
        return any(term in combined for term in support_terms)

    def _requested_result_count(self, text: str) -> int:
        match = re.search(r"\b(\d+)\b", text)
        if not match:
            return 5
        try:
            value = int(match.group(1))
        except ValueError:
            return 5
        return max(1, min(value, 10))

    def _extract_file_path(self, text: str) -> str | None:
        match = re.search(r"(?P<path>[\w./\\-]+\.[A-Za-z0-9]{1,12})", text)
        if not match:
            return None
        return match.group("path").replace("\\", "/").lstrip("./")

    def _extract_quoted_content(self, text: str) -> str | None:
        for pattern in (r'"([^"]+)"', r"'([^']+)'"):
            match = re.search(pattern, text, flags=re.S)
            if match:
                return match.group(1).strip()
        return None

    def _build_html_document(self, heading: str) -> str:
        return (
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '  <meta charset="UTF-8">\n'
            '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            "  <title>Hello World</title>\n"
            "</head>\n"
            "<body>\n"
            f"  <h1>{heading}</h1>\n"
            "</body>\n"
            "</html>\n"
        )

    def _extract_file_content(self, user_message: str) -> str | None:
        lower = user_message.lower()
        quoted = self._extract_quoted_content(user_message)
        if "html code" in lower and quoted:
            return self._build_html_document(quoted)

        patterns = [
            r"(?:with|add|put|write|content|code)\s*[:\-]?\s*(.+)$",
            r"(?:replace it with|replace with|overwrite with|update to)\s+(.+)$",
        ]
        for pattern in patterns:
            match = re.search(pattern, user_message, flags=re.I | re.S)
            if match:
                content = match.group(1).strip()
                if content:
                    return content.strip('"').strip("'")
        return quoted

    def _detect_file_instruction(self, user_message: str) -> FileInstruction | None:
        lower = user_message.lower().strip()
        file_path = self._extract_file_path(user_message)

        if re.search(r"\b(list|show)\s+(all\s+)?files\b", lower):
            return FileInstruction(action="list")

        if file_path and re.search(r"\b(where|location|path|which folder|what folder)\b", lower):
            return FileInstruction(action="locate", path=file_path)

        if re.search(r"\b(read|open|show|view)\b", lower) and file_path:
            return FileInstruction(action="read", path=file_path)

        if re.search(r"\b(create|make|add)\b", lower) and file_path:
            return FileInstruction(action="create", path=file_path, content=self._extract_file_content(user_message))

        if re.search(r"\b(update|edit|change|overwrite|replace|rewrite)\b", lower) and file_path:
            return FileInstruction(action="update", path=file_path, content=self._extract_file_content(user_message))

        return None

    def _handle_file_instruction(self, db: Session, task: Task, instruction: FileInstruction) -> str:
        workspace = task.workspace
        if instruction.action == "list":
            files = self.tool_service.list_files(workspace)
            if not files:
                return "This workspace does not have any files yet."
            preview = "\n".join(f"- {path}" for path in files[:30])
            return f"Workspace files:\n{preview}"

        if not instruction.path:
            return "I could not determine which file you want me to use."

        if instruction.action == "locate":
            workspace_root = self.tool_service._workspace_path(workspace)
            target = workspace_root / instruction.path
            exists = self.tool_service.file_exists(workspace, instruction.path)
            suffix = "It exists in this workspace." if exists else "It is not in this workspace yet."
            return f"`{instruction.path}` is in `{target.resolve()}`. {suffix}"

        if instruction.action == "read":
            if not self.tool_service.file_exists(workspace, instruction.path):
                return f"I could not find `{instruction.path}` in this workspace."
            content = self.tool_service.read_file(workspace, instruction.path)
            return f"Contents of `{instruction.path}`:\n\n{content}"

        if instruction.action in {"create", "update"}:
            if not instruction.content:
                return f"I need the content to {instruction.action} `{instruction.path}`."
            if instruction.action == "update" and not self.tool_service.file_exists(workspace, instruction.path):
                return f"I could not find `{instruction.path}` in this workspace, so I could not update it."
            action = self.tool_service.write_task_file(db, task, workspace, instruction.path, instruction.content)
            return f"I {action} `{instruction.path}` in this workspace."

        return "I could not complete that file action."

    def _research_follow_up(self, task: Task, user_message: str) -> str:
        query = user_message.strip() or task.request.strip()
        desired_count = self._requested_result_count(query)
        results = self.web_search_service.search(query, limit=max(5, desired_count))
        if not results:
            broader_query = f"{query} latest ranking official source"
            results = self.web_search_service.search(broader_query, limit=max(5, desired_count))
            query = broader_query if results else query
        if not results:
            return (
                f"I could not find live results for: {query}\n\n"
                "Please try a more specific query, for example the year, chart, or platform you want."
            )

        page_summaries: list[str] = []
        for index, result in enumerate(results[:desired_count]):
            try:
                if index >= 3:
                    page_summaries.append(result.snippet)
                    continue
                page_summaries.append(self.web_search_service.fetch_page(result.url))
            except Exception:
                page_summaries.append(result.snippet)
        return build_research_output(query, results, page_summaries, desired_count, build_prompt="Include citations")

    def generate_follow_up(self, task: Task, workspace: Workspace, history: list[dict[str, str]], user_message: str) -> str:
        if task.task_type == "support_agent" and self._is_support_domain_follow_up(task, user_message):
            try:
                return self.support_agent_service.answer_follow_up(task, workspace, history, user_message)
            except Exception:
                pass
        if task.task_type == "support_agent" and not self._is_support_domain_follow_up(task, user_message):
            try:
                return self._research_follow_up(task, user_message)
            except Exception:
                pass
        if task.task_type == "web_research":
            try:
                return self._research_follow_up(task, user_message)
            except Exception:
                pass
        return (
            self._generate_with_openai(task, history, user_message)
            or self._generate_with_ollama(task, history, user_message)
            or self._deterministic_fallback(task, history, user_message)
        )

    def list_messages(self, db: Session, task_id: int) -> list[dict[str, object]]:
        self._ensure_conversation_storage()
        task = get_task_or_404(db, task_id)
        items: list[dict[str, object]] = []
        seed_answer = task.final_output or task.blocker_report
        try:
            conversation_messages = list(task.conversation_messages)
        except OperationalError:
            self._ensure_conversation_storage()
            db.expire(task, ["conversation_messages"])
            conversation_messages = list(task.conversation_messages)
        if seed_answer and not conversation_messages:
            items.append(
                {
                    "id": 0,
                    "role": "assistant",
                    "content": seed_answer,
                    "created_at": task.completed_at or task.updated_at or datetime.now(timezone.utc),
                }
            )
        for message in sorted(conversation_messages, key=lambda item: item.created_at):
            items.append(
                {
                    "id": message.id,
                    "role": message.role,
                    "content": message.content,
                    "created_at": message.created_at,
                }
            )
        return items

    def create_follow_up(self, db: Session, task_id: int, user_message: str) -> list[dict[str, object]]:
        self._ensure_conversation_storage()
        task = get_task_or_404(db, task_id)
        history = self._conversation_history(task)
        seed_answer = task.final_output or task.blocker_report
        try:
            has_messages = bool(task.conversation_messages)
        except OperationalError:
            self._ensure_conversation_storage()
            db.expire(task, ["conversation_messages"])
            has_messages = bool(task.conversation_messages)
        if seed_answer and not has_messages:
            db.add(TaskConversationMessage(task_id=task.id, role="assistant", content=seed_answer))
            db.commit()
            db.refresh(task)
        db.add(TaskConversationMessage(task_id=task.id, role="user", content=user_message))
        db.commit()
        db.refresh(task)
        record_event(
            db,
            task_id=task.id,
            attempt_id=None,
            event_type="conversation_user",
            stage="human_gate",
            status="passed",
            message="Received a follow-up prompt on the same task.",
            evidence=user_message,
        )
        instruction = self._detect_file_instruction(user_message)
        if instruction is not None:
            reply = self._handle_file_instruction(db, task, instruction)
        else:
            reply = self.generate_follow_up(task, task.workspace, history, user_message)
        db.add(TaskConversationMessage(task_id=task.id, role="assistant", content=reply))
        task.final_output = reply
        task.updated_at = datetime.now(timezone.utc)
        db.commit()
        record_event(
            db,
            task_id=task.id,
            attempt_id=None,
            event_type="conversation_assistant",
            stage="human_gate",
            status="passed",
            message="Returned a follow-up answer inside the same task thread.",
            evidence=reply,
        )
        return self.list_messages(db, task.id)
