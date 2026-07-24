"""Live AI Agent — uses MCP tools + knowledge base. No hardcoded stubs."""

import json
import logging
from datetime import datetime, timezone

from app.agents.mcp_client import MCPClient
from app.knowledge import base as kb
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a capable AI agent with access to tools and a knowledge base.

RULES:
1. Use tools when you need current information — web search for news, arxiv for research.
2. Before answering, check if the knowledge base has relevant information.
3. For research questions, ALWAYS search ArXiv first — it has scientific papers.
4. Cite your sources with URLs when possible.
5. If a tool fails, try a different approach.
6. Be thorough but clear. Use bullet points for lists.
7. Store important facts in the knowledge base for future conversations.

TOOLS AVAILABLE:
- arxiv_search: Search scientific papers on ArXiv
- list_papers: Recent papers by author or category
- web_search: Search the web
- web_fetch: Read a web page
- knowledge_retrieve: Search past conversations and stored facts
- knowledge_store: Save a fact for future reference"""


class Agent:
    """LLM-powered agent with MCP tools and knowledge base."""

    def __init__(self) -> None:
        self.llm = LLMService()
        self.mcp = MCPClient()

    def run(self, messages: list[dict], model: str | None = None, max_tool_rounds: int = 8) -> str:
        return self.run_with_trace(messages, model=model, max_tool_rounds=max_tool_rounds)["content"]

    def run_with_trace(self, messages: list[dict], model: str | None = None, max_tool_rounds: int = 8) -> dict:
        full_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        full_messages.extend(messages)
        tool_rounds = 0
        trace: list[dict] = []

        # Inject knowledge context at the start
        user_query = messages[-1]["content"] if messages else ""
        knowledge_context = self._get_knowledge_context(user_query)
        if knowledge_context:
            full_messages.insert(1, {"role": "system", "content": f"Relevant knowledge from past conversations:\n{knowledge_context}"})

        while tool_rounds < max_tool_rounds:
            result = self.llm.chat(full_messages, model=model, tools=self.mcp.tool_definitions)
            content = result.get("content", "")
            tool_calls = result.get("tool_calls")

            if not tool_calls:
                return {"content": content, "tool_trace": trace}

            full_messages.append({"role": "assistant", "content": content, "tool_calls": tool_calls})

            for tc in tool_calls:
                func_name = tc["function"]["name"]
                func_args_str = tc["function"]["arguments"]

                # Handle knowledge tools directly
                if func_name == "knowledge_store":
                    try:
                        args = json.loads(func_args_str)
                        kb.store_fact(args.get("topic", ""), args.get("content", ""), source="agent", source_url=args.get("source_url"))
                    except Exception as e:
                        logger.warning("knowledge_store failed: %s", e)

                if func_name == "knowledge_retrieve":
                    try:
                        args = json.loads(func_args_str)
                        results = kb.search_knowledge(args.get("query", ""), limit=args.get("limit", 5))
                        conv_results = kb.search_conversations(args.get("query", ""), limit=3)
                        combined = results + conv_results
                        tool_result = json.dumps(combined, ensure_ascii=False)
                    except Exception as e:
                        tool_result = json.dumps({"error": str(e)})
                else:
                    tool_result = self.mcp.execute(func_name, func_args_str)

                trace.append(
                    {
                        "round": tool_rounds + 1,
                        "tool": func_name,
                        "arguments": json.loads(func_args_str) if func_args_str else {},
                        "result": tool_result,
                    }
                )
                full_messages.append({"role": "tool", "tool_call_id": tc["id"], "content": tool_result})

            tool_rounds += 1

        full_messages.append({"role": "user", "content": "Maximum tool calls used. Provide your best answer now."})
        final = self.llm.chat(full_messages, model=model)
        return {
            "content": final.get("content", "Maximum tool calls reached. Please try a more specific question."),
            "tool_trace": trace,
        }

    def _get_knowledge_context(self, query: str) -> str:
        """Search knowledge base for relevant context about the query."""
        if not query or len(query) < 3:
            return ""
        facts = kb.search_knowledge(query, limit=3)
        convs = kb.search_conversations(query, limit=2)
        parts = []
        for f in facts:
            parts.append(f"[{f['source']}] {f['topic']}: {f['content'][:200]}")
        for c in convs:
            parts.append(f"[past chat] {c['title']}: {c['summary'][:200]}")
        return "\n".join(parts) if parts else ""

    def get_tool_list(self) -> list[dict]:
        return [{"name": t.name, "description": t.description} for t in self.mcp._tools.values()]
