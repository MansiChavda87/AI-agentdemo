from app.services.llm_service import LLMService


class FakeError(Exception):
    def __init__(self, message: str, status_code: int | None = None, body: dict | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


def test_classifies_credit_errors():
    service = LLMService()
    err = FakeError(
        "Insufficient credits",
        status_code=402,
        body={"error": {"code": 402, "message": "Insufficient credits", "metadata": {"error_type": "payment_required"}}},
    )

    diagnostic = service._build_provider_diagnostic(err, "openai/gpt-4o-mini")

    assert diagnostic["category"] == "credits"
    assert diagnostic["status_code"] == 402
    assert diagnostic["error_type"] == "payment_required"


def test_classifies_token_limit_errors():
    service = LLMService()
    err = FakeError(
        "context length exceeded",
        status_code=400,
        body={"error": {"code": 400, "message": "context length exceeded", "metadata": {"error_type": "context_length_exceeded"}}},
    )

    diagnostic = service._build_provider_diagnostic(err, "openai/gpt-4o-mini")

    assert diagnostic["category"] == "token_limit"
    assert diagnostic["error_type"] == "context_length_exceeded"


def test_classifies_provider_errors():
    service = LLMService()
    err = FakeError(
        "No available model provider",
        status_code=503,
        body={"error": {"code": 503, "message": "No available model provider", "metadata": {"error_type": "provider_overloaded"}}},
    )

    diagnostic = service._build_provider_diagnostic(err, "openai/gpt-4o-mini")

    assert diagnostic["category"] == "provider"
    assert diagnostic["status_code"] == 503
