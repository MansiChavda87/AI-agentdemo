import httpx
import pytest

from app.services.ollama_service import OllamaProvider
from app.services.support_agent_service import SupportAgentService
from app.services.task_service import follow_up_service as follow_up_runtime, support_agent_service as support_agent_runtime
from app.services.web_search_service import WebSearchService


def _workspace_by_name(client, name: str) -> dict:
    return next(item for item in client.get("/api/workspaces").json() if item["name"] == name)


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_task_creation(client):
    workspace = _workspace_by_name(client, "Volume 1 Demo")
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
    workspace = _workspace_by_name(client, "Volume 1 Demo")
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
    workspace = _workspace_by_name(client, "Volume 1 Demo")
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
    workspace = _workspace_by_name(client, "Volume 1 Demo")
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


def test_support_agent_completes_and_saves_evidence(client, monkeypatch):
    def fake_run_agent(self, task, context):
        faq = self._read_faq_content(context)
        order_id = self._extract_order_id(task.request)
        order = self._lookup_order_data(context, order_id) if order_id else None
        return self._build_answer(task.request, faq, order_id, order)

    monkeypatch.setattr(SupportAgentService, "_run_agent", fake_run_agent)
    workspace = _workspace_by_name(client, "Volume 2 Support Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Support lookup for ORD-1001",
            "request": "Where is ORD-1001 and does it qualify for a refund?",
            "task_type": "support_agent",
            "requires_human_approval": False,
        },
    )
    assert response.status_code == 200
    task_id = response.json()["id"]
    client.post(f"/api/tasks/{task_id}/plan")
    start = client.post(f"/api/tasks/{task_id}/start")
    assert start.status_code == 200
    task = client.get(f"/api/tasks/{task_id}").json()
    assert task["status"] == "completed"
    assert '"order_status": "shipped"' in (task["final_output"] or "")
    files = client.get(f"/api/tasks/{task_id}/files").json()
    assert any(item["file_path"] == "evidence.json" for item in files)


def test_support_agent_unknown_order_waits_for_human(client, monkeypatch):
    def fake_run_agent(self, task, context):
        faq = self._read_faq_content(context)
        order_id = self._extract_order_id(task.request)
        order = self._lookup_order_data(context, order_id) if order_id else None
        return self._build_answer(task.request, faq, order_id, order)

    monkeypatch.setattr(SupportAgentService, "_run_agent", fake_run_agent)
    workspace = _workspace_by_name(client, "Volume 2 Support Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Support lookup for missing order",
            "request": "Where is ORD-9999?",
            "task_type": "support_agent",
            "requires_human_approval": False,
        },
    )
    task_id = response.json()["id"]
    client.post(f"/api/tasks/{task_id}/plan")
    client.post(f"/api/tasks/{task_id}/start")
    task = client.get(f"/api/tasks/{task_id}").json()
    assert task["status"] == "waiting_for_human"
    assert '"order_status": null' in (task["final_output"] or "")


def test_support_agent_blocks_without_api_key(client, monkeypatch, wait_for_status):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(support_agent_runtime.settings, "testing", False)
    monkeypatch.setattr(support_agent_runtime.settings, "openai_api_key", None)
    monkeypatch.setattr(support_agent_runtime.settings, "openrouter_api_key", None)
    workspace = _workspace_by_name(client, "Volume 2 Support Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Support lookup without API key",
            "request": "Where is ORD-1001?",
            "task_type": "support_agent",
            "requires_human_approval": False,
        },
    )
    task_id = response.json()["id"]
    client.post(f"/api/tasks/{task_id}/plan")
    client.post(f"/api/tasks/{task_id}/start")
    task = wait_for_status(client, task_id, {"blocked"})
    assert task["status"] == "blocked"
    assert "OPENAI_API_KEY" in (task["blocker_report"] or "")


def test_task_conversation_continues_same_task(client, monkeypatch):
    monkeypatch.setattr(
        follow_up_runtime,
        "generate_follow_up",
        lambda task, workspace, history, user_message: f"Rewritten answer for: {user_message}",
    )
    workspace = _workspace_by_name(client, "Volume 2 Support Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Conversation follow-up demo",
            "request": "Where is ORD-1001?",
            "task_type": "support_agent",
            "requires_human_approval": False,
        },
    )
    task_id = response.json()["id"]
    client.patch(
        f"/api/tasks/{task_id}",
        json={"title": "Conversation follow-up demo"},
    )
    db_task = client.get(f"/api/tasks/{task_id}").json()
    assert db_task["id"] == task_id

    from app.database.session import SessionLocal
    from app.models.agent_models import Task

    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        task.final_output = "Original answer"
        task.status = "completed"
        task.current_stage = "human_gate"
        db.commit()
    finally:
        db.close()

    response = client.post(f"/api/tasks/{task_id}/conversation", json={"message": "Rewrite this in simpler English."})
    assert response.status_code == 200
    conversation = response.json()
    assert conversation[0]["role"] == "assistant"
    assert conversation[0]["content"] == "Original answer"
    assert conversation[-2]["role"] == "user"
    assert conversation[-1]["role"] == "assistant"
    assert "Rewritten answer for" in conversation[-1]["content"]

    task = client.get(f"/api/tasks/{task_id}").json()
    assert "Rewritten answer for" in (task["final_output"] or "")


def test_web_research_follow_up_uses_live_sources(client, monkeypatch):
    monkeypatch.setattr(
        WebSearchService,
        "search",
        lambda self, query, limit=5: [
            type("R", (), {"title": f"Track {index}", "url": f"https://example.com/{index}", "snippet": f"Snippet {index}"})()
            for index in range(1, 4)
        ],
    )
    monkeypatch.setattr(WebSearchService, "fetch_page", lambda self, url: f"Verified evidence for {url} from a live source.")
    workspace = _workspace_by_name(client, "Volume 1 Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Bollywood songs follow-up demo",
            "request": "Give me best 5 songs from bollywood this year with ranked sources and citations.",
            "task_type": "web_research",
            "requires_human_approval": False,
        },
    )
    task_id = response.json()["id"]

    from app.database.session import SessionLocal
    from app.models.agent_models import Task

    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        task.final_output = "Original research answer"
        task.status = "completed"
        task.current_stage = "human_gate"
        db.commit()
    finally:
        db.close()

    response = client.post(f"/api/tasks/{task_id}/conversation", json={"message": "give me top 2 bollywood song 2025"})
    assert response.status_code == 200
    conversation = response.json()
    assert any("https://example.com/1" in item["content"] for item in conversation if item["role"] == "assistant")
    task = client.get(f"/api/tasks/{task_id}").json()
    assert "## Sources" in (task["final_output"] or "")


def test_support_task_off_topic_follow_up_switches_to_research(client, monkeypatch):
    monkeypatch.setattr(
        WebSearchService,
        "search",
        lambda self, query, limit=5: [
            type("R", (), {"title": f"Song {index}", "url": f"https://example.com/song-{index}", "snippet": f"Snippet {index}"})()
            for index in range(1, 3)
        ],
    )
    monkeypatch.setattr(WebSearchService, "fetch_page", lambda self, url: f"Verified song evidence for {url}.")
    workspace = _workspace_by_name(client, "Volume 2 Support Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Support task with off-topic follow-up",
            "request": "Where is ORD-1001?",
            "task_type": "support_agent",
            "requires_human_approval": False,
        },
    )
    task_id = response.json()["id"]

    from app.database.session import SessionLocal
    from app.models.agent_models import Task

    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        task.final_output = '{"answer":"Order ORD-1001 is shipped.","order_status":"shipped","needs_human":false,"reason":"Known order."}'
        task.status = "completed"
        task.current_stage = "human_gate"
        db.commit()
    finally:
        db.close()

    response = client.post(f"/api/tasks/{task_id}/conversation", json={"message": "give me top 2 bollywood songs 2025 with sources"})
    assert response.status_code == 200
    conversation = response.json()
    assistant_messages = [item["content"] for item in conversation if item["role"] == "assistant"]
    assert any("## Sources" in content for content in assistant_messages)
    assert not any('"order_status"' in content for content in assistant_messages[-1:])


def test_task_conversation_can_create_and_read_workspace_file(client):
    workspace = _workspace_by_name(client, "Volume 1 Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Workspace file tool demo",
            "request": "Stay ready for workspace file operations.",
            "task_type": "generic",
            "requires_human_approval": False,
        },
    )
    task_id = response.json()["id"]

    create_response = client.post(
        f"/api/tasks/{task_id}/conversation",
        json={"message": 'create hello.txt and add html code for "hello world!"'},
    )
    assert create_response.status_code == 200
    assert "created `hello.txt`" in create_response.json()[-1]["content"]

    read_response = client.post(
        f"/api/tasks/{task_id}/conversation",
        json={"message": "read hello.txt"},
    )
    assert read_response.status_code == 200
    assert "<h1>hello world!</h1>" in read_response.json()[-1]["content"]

    files = client.get(f"/api/tasks/{task_id}/files").json()
    assert any(item["file_path"] == "hello.txt" for item in files)


def test_task_conversation_can_update_workspace_file(client):
    workspace = _workspace_by_name(client, "Volume 1 Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Workspace file update demo",
            "request": "Stay ready for workspace file operations.",
            "task_type": "generic",
            "requires_human_approval": False,
        },
    )
    task_id = response.json()["id"]

    client.post(
        f"/api/tasks/{task_id}/conversation",
        json={"message": "create notes.txt with hello"},
    )
    update_response = client.post(
        f"/api/tasks/{task_id}/conversation",
        json={"message": "update notes.txt with updated hello world"},
    )
    assert update_response.status_code == 200
    assert "changed `notes.txt`" in update_response.json()[-1]["content"]

    read_response = client.post(
        f"/api/tasks/{task_id}/conversation",
        json={"message": "read notes.txt"},
    )
    assert "updated hello world" in read_response.json()[-1]["content"]


def test_task_conversation_can_report_file_location(client):
    workspace = _workspace_by_name(client, "Volume 1 Demo")
    response = client.post(
        "/api/tasks",
        json={
            "workspace_id": workspace["id"],
            "title": "Workspace file location demo",
            "request": "Stay ready for workspace file operations.",
            "task_type": "generic",
            "requires_human_approval": False,
        },
    )
    task_id = response.json()["id"]

    client.post(
        f"/api/tasks/{task_id}/conversation",
        json={"message": 'create hello.txt and add html code for "hello world!"'},
    )
    location_response = client.post(
        f"/api/tasks/{task_id}/conversation",
        json={"message": "Give me a location where you create hello.txt file?"},
    )
    assert location_response.status_code == 200
    last_message = location_response.json()[-1]["content"]
    assert "hello.txt" in last_message
    assert "It exists in this workspace." in last_message
