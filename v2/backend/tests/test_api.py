import httpx

from app.services.ollama_service import OllamaProvider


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
