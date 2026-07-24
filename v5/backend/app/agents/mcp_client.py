"""MCP Tool Client — unified tool abstraction.

Supports two modes:
1. Python-native tools (no Node.js needed): arxiv, web_search, web_fetch
2. External MCP servers via subprocess (for users with Node.js)

The agent discovers available tools from this registry, not from hardcoded code.
"""

from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Callable

from app.services.web_search_service import WebSearchService

logger = logging.getLogger(__name__)

web_search = WebSearchService()


# ── Tool definition ──────────────────────────────────────────

class Tool:
    """A single tool that the agent can call."""

    def __init__(self, name: str, description: str, parameters: dict, fn: Callable) -> None:
        self.name = name
        self.description = description
        self.parameters = parameters
        self.fn = fn

    def to_openai_tool(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def call(self, **kwargs: Any) -> str:
        try:
            result = self.fn(**kwargs)
            return json.dumps(result, ensure_ascii=False) if not isinstance(result, str) else result
        except Exception as e:
            return json.dumps({"error": str(e)})


# ── Native tool implementations ──────────────────────────────

def _arxiv_search(query: str, max_results: int = 5) -> list[dict]:
    """Search ArXiv for scientific papers."""
    url = f"http://export.arxiv.org/api/query?search_query=all:{urllib.parse.quote(query)}&start=0&max_results={max_results}"
    with urllib.request.urlopen(url, timeout=15) as resp:
        xml_data = resp.read().decode("utf-8")

    root = ET.fromstring(xml_data)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    results = []
    for entry in root.findall("atom:entry", ns):
        title_el = entry.find("atom:title", ns)
        title = title_el.text.strip().replace("\n", " ") if title_el is not None and title_el.text else "Untitled"
        summary_el = entry.find("atom:summary", ns)
        summary = summary_el.text.strip().replace("\n", " ")[:500] if summary_el is not None and summary_el.text else ""
        id_el = entry.find("atom:id", ns)
        paper_id = id_el.text.strip() if id_el is not None and id_el.text else ""
        authors = []
        for author in entry.findall("atom:author", ns):
            name_el = author.find("atom:name", ns)
            if name_el is not None and name_el.text:
                authors.append(name_el.text.strip())
        link_el = entry.find("atom:link[@rel='alternate']", ns)
        pdf_url = ""
        for link in entry.findall("atom:link", ns):
            if link.get("title") == "pdf" or link.get("type") == "application/pdf":
                pdf_url = link.get("href", "")
                break
        url = link_el.get("href", "") if link_el is not None else paper_id

        results.append({
            "title": title,
            "authors": authors[:3],
            "summary": summary[:300],
            "url": url,
            "pdf_url": pdf_url or url.replace("abs", "pdf"),
            "id": paper_id.replace("http://arxiv.org/abs/", ""),
        })
    return results


def _web_search_fn(query: str, limit: int = 5) -> list[dict]:
    """Search the web via DuckDuckGo."""
    results = web_search.search(query, limit=limit)
    return [{"title": r.title, "url": r.url, "snippet": r.snippet} for r in results]


def _web_fetch_fn(url: str) -> str:
    """Fetch and extract text from a web page."""
    return web_search.fetch_page(url)


def _list_papers(author: str = "", category: str = "", max_results: int = 10) -> list[dict]:
    """List recent papers from ArXiv by author or category."""
    if author:
        query = f"au:{urllib.parse.quote(author)}"
    elif category:
        query = f"cat:{urllib.parse.quote(category)}"
    else:
        query = "all:recent"

    url = f"http://export.arxiv.org/api/query?search_query={query}&start=0&max_results={max_results}&sortBy=submittedDate&sortOrder=descending"
    with urllib.request.urlopen(url, timeout=15) as resp:
        xml_data = resp.read().decode("utf-8")

    root = ET.fromstring(xml_data)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    results = []
    for entry in root.findall("atom:entry", ns):
        title_el = entry.find("atom:title", ns)
        title = title_el.text.strip().replace("\n", " ") if title_el is not None and title_el.text else "Untitled"
        id_el = entry.find("atom:id", ns)
        paper_id = id_el.text.strip() if id_el is not None and id_el.text else ""
        link_el = entry.find("atom:link[@rel='alternate']", ns)
        page_url = link_el.get("href", "") if link_el is not None else paper_id
        results.append({"title": title, "url": page_url, "id": paper_id.replace("http://arxiv.org/abs/", "")})
    return results


# ── Tool Registry ────────────────────────────────────────────

NATIVE_TOOLS: list[Tool] = [
    Tool(
        name="arxiv_search",
        description="Search ArXiv for scientific papers, research articles, and pre-prints. Use this for academic and research queries.",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The research topic or keyword to search for"},
                "max_results": {"type": "integer", "description": "Maximum results to return (default 5)", "default": 5},
            },
            "required": ["query"],
        },
        fn=_arxiv_search,
    ),
    Tool(
        name="web_search",
        description="Search the web for current information, news, and general knowledge.",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"},
                "limit": {"type": "integer", "description": "Number of results (default 5)", "default": 5},
            },
            "required": ["query"],
        },
        fn=_web_search_fn,
    ),
    Tool(
        name="web_fetch",
        description="Fetch and read the content of a web page. Returns the text content.",
        parameters={
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The URL to fetch"},
            },
            "required": ["url"],
        },
        fn=_web_fetch_fn,
    ),
    Tool(
        name="list_papers",
        description="List recent ArXiv papers by author name or category. Useful for staying current with research.",
        parameters={
            "type": "object",
            "properties": {
                "author": {"type": "string", "description": "Author name to search for", "default": ""},
                "category": {"type": "string", "description": "ArXiv category (e.g., cs.AI, cs.CL, stat.ML)", "default": ""},
                "max_results": {"type": "integer", "description": "Number of papers (default 10)", "default": 10},
            },
        },
        fn=_list_papers,
    ),
]


# ── MCP Client ───────────────────────────────────────────────

class MCPClient:
    """Registry + executor for all tools available to the agent."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in NATIVE_TOOLS:
            self._tools[tool.name] = tool

    @property
    def tool_definitions(self) -> list[dict]:
        return [t.to_openai_tool() for t in self._tools.values()]

    @property
    def tool_names(self) -> list[str]:
        return list(self._tools.keys())

    def execute(self, name: str, arguments: dict | str) -> str:
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                return json.dumps({"error": f"Invalid arguments JSON: {arguments}"})

        tool = self._tools.get(name)
        if not tool:
            return json.dumps({"error": f"Unknown tool: {name}. Available: {', '.join(self._tools.keys())}"})

        logger.info("MCP tool call: %s(%s)", name, arguments)
        return tool.call(**arguments)
