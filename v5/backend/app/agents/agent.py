"""Live AI Agent — MCP tools, knowledge base, vision, and file support."""

import json
import logging

from app.agents.mcp_client import MCPClient
from app.knowledge import base as kb
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a capable AI agent with tools, knowledge base, and file reading ability.

RULES:
1. Use tools for current info — web search for news, arxiv for research.
2. For research, ALWAYS search ArXiv first.
3. Cite sources with URLs.
4. If a tool fails, try a different approach.
5. Store important facts in the knowledge base.
6. When a user uploads an image, describe what you see.
7. When a user uploads a file (PDF, DOCX, TXT, MD), read and analyze it.
8. Be thorough but clear. Use bullet points for lists.
9. If an image is attached, analyze the image itself before answering.
10. Do not claim you cannot view images when an uploaded image is provided.

TOOLS:
- arxiv_search / list_papers: Scientific research
- web_search / web_fetch: Web info
- knowledge_retrieve / knowledge_store: Memory"""


class Agent:
    """LLM-powered agent with tools, knowledge, vision, and file support."""

    def __init__(self) -> None:
        self.llm = LLMService()
        self.mcp = MCPClient()

    def run(self, messages: list[dict], model: str | None = None, max_tool_rounds: int = 8, image_data_url: str | None = None) -> str:
        return self.run_with_trace(messages, model=model, max_tool_rounds=max_tool_rounds, image_data_url=image_data_url)["content"]

    def run_with_trace(self, messages: list[dict], model: str | None = None, max_tool_rounds: int = 8, image_data_url: str | None = None) -> dict:
        full_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        full_messages.extend(messages)
        tool_rounds = 0
        trace: list[dict] = []

        # Inject knowledge context
        user_query = ""
        for msg in reversed(messages):
            if isinstance(msg.get("content"), str):
                user_query = msg["content"]
                break
        knowledge_context = self._get_knowledge_context(user_query)
        if knowledge_context:
            full_messages.insert(1, {"role": "system", "content": f"Relevant knowledge:\n{knowledge_context}"})

        while tool_rounds < max_tool_rounds:
            result = self.llm.chat(full_messages, model=model, tools=self.mcp.tool_definitions, image_data_url=image_data_url if tool_rounds == 0 else None)
            content = result.get("content", "")
            tool_calls = result.get("tool_calls")

            if not tool_calls:
                return {"content": content, "tool_trace": trace}

            full_messages.append({"role": "assistant", "content": content, "tool_calls": tool_calls})

            for tc in tool_calls:
                func_name = tc["function"]["name"]
                func_args_str = tc["function"]["arguments"]

                if func_name == "knowledge_store":
                    try:
                        args = json.loads(func_args_str)
                        kb.store_fact(args.get("topic", ""), args.get("content", ""), source="agent", source_url=args.get("source_url"))
                        tool_result = json.dumps({"stored": True, "topic": args.get("topic", "")})
                    except Exception as e:
                        tool_result = json.dumps({"error": str(e)})
                elif func_name == "knowledge_retrieve":
                    try:
                        args = json.loads(func_args_str)
                        results = kb.search_knowledge(args.get("query", ""), limit=args.get("limit", 5))
                        conv_results = kb.search_conversations(args.get("query", ""), limit=3)
                        tool_result = json.dumps(results + conv_results, ensure_ascii=False)
                    except Exception as e:
                        tool_result = json.dumps({"error": str(e)})
                else:
                    tool_result = self.mcp.execute(func_name, func_args_str)

                trace.append({
                    "round": tool_rounds + 1,
                    "tool": func_name,
                    "arguments": json.loads(func_args_str) if func_args_str else {},
                    "result": tool_result[:500] if len(tool_result) > 500 else tool_result,
                })
                full_messages.append({"role": "tool", "tool_call_id": tc["id"], "content": tool_result})

            tool_rounds += 1

        full_messages.append({"role": "user", "content": "Maximum tool calls used. Provide your best answer now."})
        final = self.llm.chat(full_messages, model=model)
        return {
            "content": final.get("content", "Maximum tool calls reached."),
            "tool_trace": trace,
        }

    def _get_knowledge_context(self, query: str) -> str:
        if not query or len(query) < 3:
            return ""
        facts = kb.search_knowledge(query, limit=3)
        convs = kb.search_conversations(query, limit=2)
        parts = [f"[{f['source']}] {f['topic']}: {f['content'][:200]}" for f in facts]
        parts.extend(f"[past] {c['title']}: {c['summary'][:200]}" for c in convs)
        return "\n".join(parts) if parts else ""

    def get_tool_list(self) -> list[dict]:
        return [{"name": t.name, "description": t.description} for t in self.mcp._tools.values()]
