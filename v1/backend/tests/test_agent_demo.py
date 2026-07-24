def test_agent_demo_stream_finishes_successfully(client):
    with client.stream("GET", "/api/agent-demo/stream") as response:
        assert response.status_code == 200
        body = "".join(response.iter_text())
    assert "Acceptance check passed" in body
