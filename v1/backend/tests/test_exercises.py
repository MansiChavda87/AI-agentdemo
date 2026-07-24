import httpx

from app.services.exercise_service import get_exercise
from app.services.ollama_service import OllamaService


def test_exercises_endpoint_does_not_expose_answers(client):
    response = client.get("/api/exercises")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 4
    assert "correct_answer" not in data[0]


def test_correct_single_call_answer_is_accepted(client, monkeypatch):
    monkeypatch.setattr(OllamaService, "generate_explanation", lambda self, exercise_id, selected_answer: "fallback")
    response = client.post("/api/exercises/check", json={"exercise_id": 1, "selected_answer": "single_call"})
    assert response.status_code == 200
    assert response.json()["correct"] is True


def test_correct_agent_loop_answer_is_accepted(client, monkeypatch):
    monkeypatch.setattr(OllamaService, "generate_explanation", lambda self, exercise_id, selected_answer: "fallback")
    response = client.post("/api/exercises/check", json={"exercise_id": 2, "selected_answer": "agent_loop"})
    assert response.status_code == 200
    assert response.json()["correct"] is True


def test_invalid_exercise_id_returns_controlled_error(client, monkeypatch):
    monkeypatch.setattr(OllamaService, "generate_explanation", lambda self, exercise_id, selected_answer: "fallback")
    response = client.post("/api/exercises/check", json={"exercise_id": 999, "selected_answer": "single_call"})
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_invalid_answer_value_is_rejected(client):
    response = client.post("/api/exercises/check", json={"exercise_id": 1, "selected_answer": "bad_value"})
    assert response.status_code == 422


def test_ollama_failure_uses_fallback_explanation(monkeypatch):
    def raise_http_error(self, *args, **kwargs):
        raise httpx.ConnectError("unavailable")

    monkeypatch.setattr(httpx.Client, "post", raise_http_error)
    explanation = OllamaService().generate_explanation(1, "single_call")
    assert explanation == get_exercise(1).fallback_explanation
