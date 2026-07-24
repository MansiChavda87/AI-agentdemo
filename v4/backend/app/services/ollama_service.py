import logging

import httpx

from app.core.config import get_settings
from app.services.ai_provider import AIProvider


logger = logging.getLogger(__name__)


class OllamaProvider(AIProvider):
    def __init__(self) -> None:
        self.settings = get_settings()

    def is_available(self) -> bool:
        try:
            with httpx.Client(base_url=self.settings.ollama_base_url, timeout=5) as client:
                response = client.get("/api/tags")
                return response.status_code == 200
        except Exception:
            return False

    def generate_plan(self, task_request: str, fallback: dict[str, str]) -> dict[str, str]:
        prompt = (
            "Return a concise JSON-like planning summary with goal, scope, risks, verification, and stop_condition "
            "for a safe coding agent task.\n"
            f"Task request: {task_request}"
        )
        try:
            with httpx.Client(base_url=self.settings.ollama_base_url, timeout=self.settings.ollama_timeout_seconds) as client:
                response = client.post(
                    "/api/generate",
                    json={
                        "model": self.settings.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                    },
                )
                response.raise_for_status()
                text = (response.json().get("response") or "").strip()
                if text:
                    return {
                        "goal": fallback["goal"],
                        "scope": text[:400],
                        "risks": fallback["risks"],
                        "verification": fallback["verification"],
                        "stop_condition": fallback["stop_condition"],
                    }
        except Exception as exc:
            logger.warning("Falling back to deterministic planning output: %s", exc)
        return fallback
