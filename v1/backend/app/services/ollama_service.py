import logging

import httpx

from app.core.config import get_settings
from app.services.exercise_service import get_exercise


logger = logging.getLogger(__name__)


class OllamaService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def generate_explanation(self, exercise_id: int, selected_answer: str) -> str:
        exercise = get_exercise(exercise_id)
        prompt = (
            "Explain briefly why this task is either a single AI model call or an agent loop. "
            "Use 1-2 sentences, plain language, and keep it educational.\n"
            f"Scenario: {exercise.scenario}\n"
            f"Selected answer: {selected_answer}\n"
            f"Correct answer: {exercise.correct_answer.value}"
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
                data = response.json()
                text = (data.get("response") or "").strip()
                if text:
                    return text
        except Exception as exc:
            logger.warning("Falling back to static explanation for exercise %s: %s", exercise_id, exc)

        return exercise.fallback_explanation
