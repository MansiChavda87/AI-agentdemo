def test_attempt_score_is_calculated_correctly(client):
    response = client.post(
        "/api/attempts",
        json={
            "submitted_answers": [
                {"exercise_id": 1, "selected_answer": "single_call"},
                {"exercise_id": 2, "selected_answer": "agent_loop"},
                {"exercise_id": 3, "selected_answer": "single_call"},
                {"exercise_id": 4, "selected_answer": "single_call"},
            ]
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["score"] == 3
    assert data["percentage"] == 75.0
