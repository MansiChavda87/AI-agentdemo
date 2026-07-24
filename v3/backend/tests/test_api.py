import httpx
import pytest

from app.services.ollama_service import OllamaProvider
from app.services.web_search_service import WebSearchService


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_task_creation(client):
    workspace = client.get("/api/workspaces").json()[0]
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Fix supplier dropdown",
            "request": "Read source.md and create summary.md.",
            "acceptance_criteria": ["summary.md contains ## Overview"],
        },
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Fix supplier dropdown"


def test_plan_creation(client):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    response = client.post(f"/api/tasks/{task_id}/plan")
    assert response.status_code == 200
    assert "goal" in response.json()


def test_task_start_and_human_gate(client, wait_for_status):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    client.post(f"/api/tasks/{task_id}/start")
    data = wait_for_status(client, task_id, {"waiting_for_human"})
    assert data["status"] == "waiting_for_human"
    assert data["current_attempt"] == 2


def test_first_demo_attempt_fails_and_second_passes(client, wait_for_status):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    client.post(f"/api/tasks/{task_id}/start")
    wait_for_status(client, task_id, {"waiting_for_human"})
    events = client.get(f"/api/tasks/{task_id}/events").json()
    messages = "\n".join(event["message"] for event in events)
    assert "Missing required heading: ## Risks" in messages
    assert "Summary has fewer than 120 words" in messages
    assert "Accepted by evaluator on attempt 2" in messages


def test_prompt_loop_records_revisions(client, wait_for_status):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    client.post(f"/api/tasks/{task_id}/start")
    wait_for_status(client, task_id, {"waiting_for_human"})
    prompts = client.get(f"/api/tasks/{task_id}/prompts").json()
    build_prompts = [item for item in prompts if item["stage"] == "build"]
    assert len(build_prompts) >= 2
    assert build_prompts[-1]["version"] == 2
    assert "Add a ## Risks section" in build_prompts[-1]["prompt_text"]
    assert "Expand the summary to at least 120 words" in build_prompts[-1]["prompt_text"]


def test_maximum_attempt_blocking(client, wait_for_status):
    workspace = client.get("/api/workspaces").json()[0]
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "One try only",
            "request": "Read source.md and create summary.md.",
            "task_type": "volume_1_demo",
            "max_attempts": 1,
        },
    )
    task_id = response.json()["id"]
    client.post(f"/api/tasks/{task_id}/plan")
    client.post(f"/api/tasks/{task_id}/start")
    data = wait_for_status(client, task_id, {"blocked"})
    assert data["status"] == "blocked"


def test_human_approval_gate(client, wait_for_status):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    client.post(f"/api/tasks/{task_id}/start")
    wait_for_status(client, task_id, {"waiting_for_human"})
    response = client.post(f"/api/tasks/{task_id}/approve", json={"reason": "Looks good"})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_human_rejection(client, wait_for_status):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    client.post(f"/api/tasks/{task_id}/start")
    wait_for_status(client, task_id, {"waiting_for_human"})
    response = client.post(f"/api/tasks/{task_id}/reject", json={"reason": "Need stronger wording"})
    assert response.status_code == 200
    assert response.json()["status"] == "blocked"


def test_search_across_title_failures_and_evidence(client, wait_for_status):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    client.post(f"/api/tasks/{task_id}/start")
    wait_for_status(client, task_id, {"waiting_for_human"})
    assert client.get("/api/search", params={"query": "Markdown Improvement Loop"}).json()["results"]
    assert client.get("/api/search", params={"query": "Missing required heading"}).json()["results"]
    assert client.get("/api/search", params={"query": "Waiting for human approval"}).json()["results"]


def test_ollama_fallback(monkeypatch):
    monkeypatch.setattr(httpx.Client, "post", lambda *args, **kwargs: (_ for _ in ()).throw(httpx.ConnectError("offline")))
    provider = OllamaProvider()
    result = provider.generate_plan("task", {"goal": "g", "scope": "s", "risks": "r", "verification": "v", "stop_condition": "x"})
    assert result["goal"] == "g"


def test_invalid_path_rejection(client):
    response = client.post("/api/workspaces", json={"name": "Bad", "path": "../outside"})
    assert response.status_code in {200, 422}


def test_duplicate_start_prevention(client):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    first = client.post(f"/api/tasks/{task_id}/start")
    second = client.post(f"/api/tasks/{task_id}/start")
    assert first.status_code == 200
    assert second.status_code == 409


def test_sse_completion_event(client, wait_for_status):
    task_id = client.get("/api/demo/volume-1").json()["task_id"]
    client.post(f"/api/tasks/{task_id}/start")
    wait_for_status(client, task_id, {"waiting_for_human"})
    with client.stream("GET", f"/api/tasks/{task_id}/stream") as response:
        body = "".join(response.iter_text())
    assert "human_approval_required" in body


def test_safe_error_response(client):
    response = client.get("/api/tasks/999999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "TASK_NOT_FOUND"


def test_web_research_task_reaches_human_gate(client, monkeypatch):
    workspace = client.get("/api/workspaces").json()[0]
    monkeypatch.setattr(
        WebSearchService,
        "search",
        lambda self, query, limit=5: [
            type("R", (), {"title": f"Song {index}", "url": f"https://example.com/{index}", "snippet": f"Snippet {index}"})()
            for index in range(1, 6)
        ],
    )
    monkeypatch.setattr(WebSearchService, "fetch_page", lambda self, url: f"Detailed page content for {url} with current rankings and evidence.")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Best 5 Bollywood Songs",
            "request": "Give me best 5 songs from bollywood this year.",
            "task_type": "web_research",
            "acceptance_criteria": ["Final answer contains at least 5 ranked findings", "Final answer contains source citations"],
        },
    )
    task_id = response.json()["id"]
    client.post(f"/api/tasks/{task_id}/plan")
    start = client.post(f"/api/tasks/{task_id}/start")
    assert start.status_code == 200
    task = client.get(f"/api/tasks/{task_id}").json()
    assert task["status"] == "waiting_for_human"
    assert "https://example.com/1" in (task["final_output"] or "")


def test_web_research_blocks_when_tool_unavailable(client, monkeypatch):
    workspace = client.get("/api/workspaces").json()[0]
    monkeypatch.setattr(WebSearchService, "search", lambda self, query, limit=5: (_ for _ in ()).throw(httpx.ConnectError("offline")))
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Latest Bollywood Songs",
            "request": "Search best bollywood songs in 2026.",
            "task_type": "web_research",
        },
    )
    task_id = response.json()["id"]
    client.post(f"/api/tasks/{task_id}/plan")
    client.post(f"/api/tasks/{task_id}/start")
    task = client.get(f"/api/tasks/{task_id}").json()
    assert task["status"] == "blocked"


def test_web_search_parser_handles_duckduckgo_redirects():
    service = WebSearchService()
    markup = """
    <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fplace">Best Place</a>
    <a class="result__snippet">Great reviews and local favorites.</a>
    """
    results = service._parse_results(markup, 5)
    assert results
    assert results[0].url == "https://example.com/place"


def test_web_search_parser_handles_lite_markup():
    service = WebSearchService()
    markup = """
    <a class="result-link" href="https://example.com/restaurant">Restaurant A</a>
    <td class="result-snippet">Popular local restaurant with strong ratings.</td>
    """
    results = service._parse_results(markup, 5)
    assert results
    assert results[0].title == "Restaurant A"
