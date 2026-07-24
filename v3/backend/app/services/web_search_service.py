import html
import json
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, quote, unquote, urlparse

import httpx

from app.core.config import get_settings
from app.core.exceptions import ValidationAppError


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


class WebSearchService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _client(self, timeout_seconds: int) -> httpx.Client:
        return httpx.Client(
            timeout=timeout_seconds,
            headers={"User-Agent": self.settings.web_user_agent},
            follow_redirects=True,
        )

    def search(self, query: str, limit: int = 5) -> list[SearchResult]:
        providers = [
            f"https://html.duckduckgo.com/html/?q={quote(query)}",
            f"https://lite.duckduckgo.com/lite/?q={quote(query)}",
        ]
        with self._client(self.settings.web_search_timeout_seconds) as client:
            for search_url in providers:
                response = client.get(search_url)
                response.raise_for_status()
                results = self._parse_results(response.text, limit)
                if results:
                    return results
        return []

    def fetch_page(self, url: str) -> str:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            raise ValidationAppError("INVALID_URL", "Only http and https pages are allowed.")
        with self._client(self.settings.web_fetch_timeout_seconds) as client:
            response = client.get(url)
            response.raise_for_status()
            text = re.sub(r"<script[\s\S]*?</script>", " ", response.text, flags=re.I)
            text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
            text = re.sub(r"<[^>]+>", " ", text)
            text = html.unescape(re.sub(r"\s+", " ", text)).strip()
            return text[:5000]

    def _parse_results(self, markup: str, limit: int) -> list[SearchResult]:
        results: list[SearchResult] = []
        patterns = [
            re.compile(
                r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="(?P<url>[^"]+)"[^>]*>(?P<title>.*?)</a>[\s\S]{0,1200}?<a[^>]*class="[^"]*result__snippet[^"]*"[^>]*>(?P<snippet>.*?)</a>',
                flags=re.I,
            ),
            re.compile(
                r'<a[^>]*class="[^"]*result-link[^"]*"[^>]*href="(?P<url>[^"]+)"[^>]*>(?P<title>.*?)</a>[\s\S]{0,1200}?(?:<td[^>]*class="[^"]*result-snippet[^"]*"[^>]*>|<span[^>]*class="[^"]*result-snippet[^"]*"[^>]*>)(?P<snippet>.*?)(?:</td>|</span>)',
                flags=re.I,
            ),
        ]
        for pattern in patterns:
            for match in pattern.finditer(markup):
                url = self._normalize_result_url(match.group("url"))
                title = self._clean_text(match.group("title"))
                snippet = self._clean_text(match.group("snippet"))
                if not url or not title:
                    continue
                if any(existing.url == url for existing in results):
                    continue
                results.append(SearchResult(title=title, url=url, snippet=snippet))
                if len(results) >= limit:
                    return results
        return results

    def _normalize_result_url(self, url: str) -> str:
        clean_url = html.unescape(url).strip()
        parsed = urlparse(clean_url)
        if parsed.netloc.endswith("duckduckgo.com") and parsed.path == "/l/":
            uddg = parse_qs(parsed.query).get("uddg", [])
            if uddg:
                return unquote(uddg[0])
        return clean_url

    def _clean_text(self, value: str) -> str:
        return html.unescape(re.sub(r"<[^>]+>", "", value)).strip()


def build_research_output(query: str, results: list[SearchResult], page_summaries: list[str], desired_count: int, build_prompt: str | None = None) -> str:
    require_citations = True if not build_prompt else "citation" in build_prompt.lower()
    lines = [
        "# Research Summary",
        "",
        f"Query: {query}",
        "",
        "## Top Findings",
    ]
    for index, result in enumerate(results[:desired_count], start=1):
        summary = page_summaries[index - 1][:220].strip() if index - 1 < len(page_summaries) else result.snippet
        lines.append(f"{index}. **{result.title}**")
        if require_citations:
            lines.append(f"   - Source: {result.url}")
        lines.append(f"   - Evidence: {summary}")
    lines.extend(["", "## Sources"])
    if require_citations:
        for result in results:
            lines.append(f"- {result.title} - {result.url}")
    return "\n".join(lines)


def serialize_results(results: list[SearchResult]) -> str:
    return json.dumps([result.__dict__ for result in results], ensure_ascii=True)
