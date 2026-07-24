"""Dynamic tool registry — agents discover tools at runtime."""

import json
from typing import Any, Callable

from app.services.web_search_service import WebSearchService

web_search = WebSearchService()


# Tool definitions for OpenAI function calling
TOOL_DEFS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for current information, news, or data. Use this for any question that needs up-to-date information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_fetch_page",
            "description": "Fetch and read the content of a web page.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "The URL to fetch"},
                },
                "required": ["url"],
            },
        },
    },
]


def execute_tool(name: str, args: dict[str, Any]) -> str:
    """Execute a tool by name with given args. Returns result text."""
    if name == "web_search":
        query = args.get("query", "")
        results = web_search.search(query, limit=5)
        if not results:
            return json.dumps({"error": "No search results found", "query": query})
        return json.dumps(
            [{"title": r.title, "url": r.url, "snippet": r.snippet} for r in results],
            ensure_ascii=False,
        )

    if name == "web_fetch_page":
        url = args.get("url", "")
        try:
            text = web_search.fetch_page(url)
            return text[:4000]
        except Exception as e:
            return json.dumps({"error": f"Failed to fetch page: {e}"})

    return json.dumps({"error": f"Unknown tool: {name}"})
