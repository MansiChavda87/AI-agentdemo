"""Live AI Agent — no hardcoded stubs, uses real LLM with dynamic tools."""

import json
import logging

from app.agents.tools import TOOL_DEFS, execute_tool
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a capable AI agent. You have access to tools. Use them when needed.

Rules:
1. Think step by step. For multi-step tasks, use tools one at a time.
2. When you have enough information, provide a clear, well-structured answer.
3. If you use web search, cite your sources with URLs.
4. Be concise but thorough.
5. If a tool fails, try an alternative approach.
6. Never make up facts — use tools to verify."""


class Agent:
    """LLM-powered agent with dynamic tool calling."""

    def __init__(self) -> None:
        self.llm = LLMService()

    def run(self, messages: list[dict], model: str | None = None, max_tool_rounds: int = 6) -> str:
        """Run agent with tools. Returns final text response."""
        full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
        tool_rounds = 0

        while tool_rounds < max_tool_rounds:
            result = self.llm.chat(full_messages, model=model, tools=TOOL_DEFS)
            content = result.get("content", "")
            tool_calls = result.get("tool_calls")

            if not tool_calls:
                return content

            full_messages.append({"role": "assistant", "content": content, "tool_calls": tool_calls})

            for tc in tool_calls:
                func_name = tc["function"]["name"]
                try:
                    func_args = json.loads(tc["function"]["arguments"])
                except json.JSONDecodeError:
                    func_args = {}

                logger.info("Tool call: %s(%s)", func_name, func_args)
                tool_result = execute_tool(func_name, func_args)

                full_messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": tool_result,
                })

            tool_rounds += 1

        # Max rounds reached — ask LLM to summarize
        full_messages.append({"role": "user", "content": "You have used the maximum number of tool calls. Please provide your best answer based on the information you've gathered so far."})
        final = self.llm.chat(full_messages, model=model)
        return final.get("content", "I reached the maximum number of tool calls. Please try a more specific question.")
