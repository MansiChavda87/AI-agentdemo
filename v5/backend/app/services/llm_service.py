import json
import logging
import os

from openai import OpenAI

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMService:
    """LLM abstraction: tries OpenRouter first, falls back to Ollama."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _openai_client(self) -> OpenAI | None:
        key = self.settings.effective_api_key or os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
        if not key:
            return None
        base = self.settings.effective_base_url or self.settings.openrouter_base_url
        headers = {"HTTP-Referer": "http://localhost:5173", "X-Title": self.settings.app_name} if self.settings.using_openrouter else None
        return OpenAI(api_key=key, base_url=base, default_headers=headers)

    def _ollama_client(self) -> OpenAI:
        return OpenAI(api_key="ollama", base_url=f"{self.settings.ollama_base_url}/v1")

    def chat(self, messages: list[dict], model: str | None = None, tools: list | None = None) -> dict:
        """Chat with LLM. Tries OpenRouter/OpenAI first, then Ollama."""
        model = model or self.settings.agent_model

        # Try cloud provider
        client = self._openai_client()
        if client:
            try:
                kwargs = {"model": model, "messages": messages, "temperature": 0.3}
                if tools:
                    kwargs["tools"] = tools
                    kwargs["tool_choice"] = "auto"
                response = client.chat.completions.create(**kwargs)
                return self._parse_response(response)
            except Exception as e:
                logger.warning("Cloud LLM failed (%s), trying Ollama: %s", model, e)

        # Fallback to Ollama
        try:
            ollama = self._ollama_client()
            kwargs = {"model": self.settings.ollama_model, "messages": messages, "temperature": 0.3}
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"
            response = ollama.chat.completions.create(**kwargs)
            return self._parse_response(response)
        except Exception as e:
            logger.error("Ollama also failed: %s", e)
            return {"role": "assistant", "content": f"I encountered an error: no LLM provider available. Please check your API key or Ollama connection.\n\nDetails: {e}", "tool_calls": None}

    def generate(self, prompt: str, model: str | None = None) -> str:
        """One-shot generation (for plans, summaries, etc.)."""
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
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in message.tool_calls
            ]
        return result
