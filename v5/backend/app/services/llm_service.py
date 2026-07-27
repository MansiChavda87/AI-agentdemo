"""LLM Service — supports text, vision (images), and tool calling."""

import json
import logging
import os

from openai import OpenAI

from app.core.config import get_settings

logger = logging.getLogger(__name__)

VISION_MODELS = {"openai/gpt-4o", "openai/gpt-4o-mini", "openai/gpt-4o-2024-08-06", "openai/gpt-4o-mini-2024-07-18", "gpt-4o", "gpt-4o-mini", "gpt-4o-2024-08-06", "gpt-4o-mini-2024-07-18", "claude-3-5-sonnet-20241022", "claude-3-5-sonnet-latest", "anthropic/claude-3.5-sonnet", "gemini-2.0-flash-001", "google/gemini-2.0-flash-001"}


class LLMService:
    """LLM abstraction: tries OpenRouter first, falls back to Ollama. Supports vision."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def is_vision_capable(self, model: str | None = None) -> bool:
        model = model or self.settings.agent_model
        return model in VISION_MODELS or any(v in model for v in ["gpt-4o", "vision", "gemini", "claude-3.5", "claude-3-5"])

    def _openai_client(self) -> OpenAI | None:
        key = self.settings.effective_api_key or os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
        if not key:
            return None
        base = self.settings.effective_base_url or self.settings.openrouter_base_url
        headers = {"HTTP-Referer": "http://localhost:5173", "X-Title": self.settings.app_name} if self.settings.using_openrouter else None
        return OpenAI(api_key=key, base_url=base, default_headers=headers)

    def _ollama_client(self) -> OpenAI:
        return OpenAI(api_key="ollama", base_url=f"{self.settings.ollama_base_url}/v1")

    def _build_messages(self, messages: list[dict], image_data_url: str | None = None) -> list[dict]:
        """Build messages list, optionally injecting an image into the most recent user message."""
        if not image_data_url:
            return messages

        result = list(messages)
        target_index = None
        for i in range(len(result) - 1, -1, -1):
            msg = result[i]
            if msg["role"] == "user" and isinstance(msg["content"], str):
                target_index = i
                break

        if target_index is not None:
            msg = result[target_index]
            result[target_index] = {
                "role": "user",
                "content": [
                    {"type": "text", "text": msg["content"]},
                    {"type": "image_url", "image_url": {"url": image_data_url, "detail": "high"}},
                ],
            }
        else:
            result.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": "Analyze this uploaded image."},
                    {"type": "image_url", "image_url": {"url": image_data_url, "detail": "high"}},
                ],
            })

        return result

    def chat(self, messages: list[dict], model: str | None = None, tools: list | None = None, image_data_url: str | None = None) -> dict:
        """Chat with LLM. Supports vision via image_data_url."""
        model = model or self.settings.agent_model
        final_messages = self._build_messages(messages, image_data_url)
        cloud_error: str | None = None

        # Try cloud provider
        client = self._openai_client()
        if client:
            try:
                kwargs = {"model": model, "messages": final_messages, "temperature": 0.3, "max_tokens": 4096}
                if tools:
                    kwargs["tools"] = tools
                    kwargs["tool_choice"] = "auto"
                response = client.chat.completions.create(**kwargs)
                return self._parse_response(response)
            except Exception as e:
                cloud_error = str(e)
                logger.warning("Cloud LLM failed (%s), trying Ollama: %s", model, e)
        else:
            cloud_error = "No OPENROUTER_API_KEY or OPENAI_API_KEY configured"
            logger.warning("Cloud LLM unavailable: %s", cloud_error)

        # Fallback to Ollama (vision may not work here)
        try:
            ollama = self._ollama_client()
            kwargs = {"model": self.settings.ollama_model, "messages": final_messages, "temperature": 0.3}
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"
            response = ollama.chat.completions.create(**kwargs)
            return self._parse_response(response)
        except Exception as e:
            logger.error("Ollama also failed: %s", e)
            return {
                "role": "assistant",
                "content": (
                    "Error: No LLM provider available.\n\n"
                    f"Cloud provider ({model}): {cloud_error}\n\n"
                    f"Ollama ({self.settings.ollama_model}): {e}"
                ),
                "tool_calls": None,
            }

    def generate(self, prompt: str, model: str | None = None) -> str:
        result = self.chat([{"role": "user", "content": prompt}], model=model)
        return result.get("content", "")

    def _parse_response(self, response) -> dict:
        choice = response.choices[0]
        message = choice.message
        result = {"role": "assistant", "content": message.content or "", "tool_calls": None}
        if message.tool_calls:
            result["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": getattr(tc, "type", "function") or "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in message.tool_calls
            ]
        return result
