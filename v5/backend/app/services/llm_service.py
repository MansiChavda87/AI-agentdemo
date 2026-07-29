"""LLM service supporting text, vision, tool calling, and provider diagnostics."""

import logging
import os
import re
from typing import Any

from openai import OpenAI

from app.core.config import get_settings

logger = logging.getLogger(__name__)

VISION_MODELS = {
    "openai/gpt-4o",
    "openai/gpt-4o-mini",
    "openai/gpt-4o-2024-08-06",
    "openai/gpt-4o-mini-2024-07-18",
    "gpt-4o",
    "gpt-4o-mini",
    "gpt-4o-2024-08-06",
    "gpt-4o-mini-2024-07-18",
    "claude-3-5-sonnet-20241022",
    "claude-3-5-sonnet-latest",
    "anthropic/claude-3.5-sonnet",
    "gemini-2.0-flash-001",
    "google/gemini-2.0-flash-001",
}


class LLMService:
    """LLM abstraction that tries OpenRouter first, then falls back to Ollama."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def is_vision_capable(self, model: str | None = None) -> bool:
        model = model or self.settings.agent_model
        return model in VISION_MODELS or any(
            token in model for token in ["gpt-4o", "vision", "gemini", "claude-3.5", "claude-3-5"]
        )

    def _openai_client(self) -> OpenAI | None:
        key = self.settings.effective_api_key or os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
        if not key:
            return None
        base = self.settings.effective_base_url or self.settings.openrouter_base_url
        headers = {"HTTP-Referer": "http://localhost:5173", "X-Title": self.settings.app_name} if self.settings.using_openrouter else None
        return OpenAI(api_key=key, base_url=base, default_headers=headers)

    def _ollama_client(self) -> OpenAI:
        return OpenAI(api_key="ollama", base_url=f"{self.settings.ollama_base_url}/v1")

    def _extract_error_payload(self, exc: Exception) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "message": str(exc),
            "status_code": getattr(exc, "status_code", None),
            "error_type": None,
            "provider_code": None,
        }

        response = getattr(exc, "response", None)
        if payload["status_code"] is None and response is not None:
            payload["status_code"] = getattr(response, "status_code", None)

        body = getattr(exc, "body", None)
        if isinstance(body, dict):
            error = body.get("error", body)
            metadata = error.get("metadata", {}) if isinstance(error, dict) else {}
            if isinstance(error, dict):
                payload["message"] = error.get("message", payload["message"])
                payload["status_code"] = error.get("code", payload["status_code"])
                payload["error_type"] = error.get("error_type") or metadata.get("error_type") or body.get("error_type")
            else:
                payload["error_type"] = body.get("error_type")
            if isinstance(metadata, dict):
                payload["provider_code"] = metadata.get("provider_code")

        message = payload["message"] or ""
        if not payload["status_code"]:
            match = re.search(r"\b([45]\d{2})\b", message)
            if match:
                payload["status_code"] = int(match.group(1))

        lower = message.lower()
        if not payload["error_type"]:
            known_types = [
                "context_length_exceeded",
                "max_tokens_exceeded",
                "token_limit_exceeded",
                "string_too_long",
                "payment_required",
                "rate_limit_exceeded",
                "provider_overloaded",
                "provider_unavailable",
                "authentication",
                "invalid_request",
                "invalid_prompt",
                "not_found",
            ]
            for error_type in known_types:
                if error_type in lower:
                    payload["error_type"] = error_type
                    break

        return payload

    def _build_provider_diagnostic(self, exc: Exception, model: str) -> dict[str, Any]:
        payload = self._extract_error_payload(exc)
        status_code = payload.get("status_code")
        error_type = payload.get("error_type")
        message = (payload.get("message") or "").strip()
        lower = message.lower()

        category = "unknown"
        title = "OpenRouter request failed"
        summary = "The cloud model request failed before a response completed."
        suggestions = [
            "Retry once in case the failure was transient.",
            "Switch to a different model if the same request keeps failing.",
        ]

        token_types = {"context_length_exceeded", "max_tokens_exceeded", "token_limit_exceeded", "string_too_long"}
        provider_types = {"provider_overloaded", "provider_unavailable"}

        if error_type in token_types or any(
            phrase in lower
            for phrase in ["context length", "max_tokens", "max completion tokens", "token limit", "too long"]
        ):
            category = "token_limit"
            title = "Token or context limit reached"
            summary = "The request was larger than the selected model or provider would accept."
            suggestions = [
                "Shorten the prompt or trim earlier conversation turns.",
                "Reduce file content or split large inputs into smaller chunks.",
                "Lower the expected output length or switch to a model with a larger context window.",
            ]
        elif status_code == 402 or error_type == "payment_required" or "insufficient credits" in lower:
            category = "credits"
            title = "OpenRouter credits are exhausted"
            summary = "The request was rejected because the account or API key does not have enough credits."
            suggestions = [
                "Add credits in OpenRouter and retry the request.",
                "Confirm the active API key belongs to the intended project or workspace.",
                "Use the Ollama fallback or another local model while cloud credits are unavailable.",
            ]
        elif status_code in {502, 503} or error_type in provider_types or any(
            phrase in lower
            for phrase in ["no available model provider", "model is down", "provider is temporarily overloaded", "provider returned an invalid response"]
        ):
            category = "provider"
            title = "Provider routing problem"
            summary = "OpenRouter could not find a healthy provider for this model request."
            suggestions = [
                "Retry after a short delay if the provider is overloaded.",
                "Switch to a different model or relax provider-specific routing requirements.",
                "If you are sending tools or large outputs, confirm the selected provider supports them.",
            ]
        elif status_code == 429 or error_type == "rate_limit_exceeded" or "rate limit" in lower:
            category = "rate_limit"
            title = "Rate limit exceeded"
            summary = "The request hit a request or token throughput limit."
            suggestions = [
                "Wait briefly before retrying, especially if OpenRouter returned a Retry-After value.",
                "Reduce concurrent requests or lower token usage per request.",
                "Try another model or provider if this workload is bursty.",
            ]
        elif status_code == 401 or error_type == "authentication" or "invalid credentials" in lower:
            category = "authentication"
            title = "OpenRouter authentication failed"
            summary = "The API key is missing, invalid, expired, or not being loaded by the app."
            suggestions = [
                "Verify OPENROUTER_API_KEY or OPENAI_API_KEY is set correctly.",
                "Restart the backend after changing environment variables.",
                "Confirm the key has permission to use the selected model.",
            ]
        elif status_code == 404 or error_type == "not_found" or "no such model" in lower or "model not found" in lower:
            category = "model"
            title = "Model not available"
            summary = "The requested model name is not available from the current provider."
            suggestions = [
                "Pick a model that exists in the v5 settings list.",
                "Check whether the model supports the requested capability, such as tools or vision.",
                "Retry with a broadly available fallback model.",
            ]
        elif status_code == 400 or error_type in {"invalid_request", "invalid_prompt"}:
            category = "request"
            title = "Request rejected by provider"
            summary = "The provider refused the payload because part of the request format or content was invalid."
            suggestions = [
                "Review the latest prompt or attachment for malformed input.",
                "Retry without the file attachment to isolate the failing field.",
                "Switch models if the current provider has stricter request constraints.",
            ]

        return {
            "category": category,
            "title": title,
            "summary": summary,
            "status_code": status_code,
            "error_type": error_type,
            "provider_code": payload.get("provider_code"),
            "model": model,
            "provider": "openrouter" if self.settings.using_openrouter else "openai-compatible",
            "message": message,
            "suggestions": suggestions,
        }

    def _format_diagnostic_message(self, diagnostic: dict[str, Any], fallback_error: str | None = None) -> str:
        lines = [
            f"Error: {diagnostic['title']}.",
            "",
            diagnostic["summary"],
        ]
        if diagnostic.get("status_code") or diagnostic.get("error_type"):
            details = []
            if diagnostic.get("status_code"):
                details.append(f"status {diagnostic['status_code']}")
            if diagnostic.get("error_type"):
                details.append(f"type {diagnostic['error_type']}")
            lines.extend(["", f"Details: {', '.join(details)}."])
        if diagnostic.get("message"):
            lines.extend(["", f"Provider message: {diagnostic['message']}"])
        if diagnostic.get("suggestions"):
            lines.extend(["", "Try this:"])
            lines.extend([f"- {item}" for item in diagnostic["suggestions"][:3]])
        if fallback_error:
            lines.extend(["", f"Ollama fallback also failed: {fallback_error}"])
        return "\n".join(lines)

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
        provider_status: dict[str, Any] = {
            "active_provider": "cloud",
            "cloud_model": model,
            "fallback_model": self.settings.ollama_model,
            "used_fallback": False,
            "cloud_available": False,
            "diagnostic": None,
        }

        client = self._openai_client()
        if client:
            provider_status["cloud_available"] = True
            try:
                kwargs = {"model": model, "messages": final_messages, "temperature": 0.3, "max_tokens": 4096}
                if tools:
                    kwargs["tools"] = tools
                    kwargs["tool_choice"] = "auto"
                response = client.chat.completions.create(**kwargs)
                result = self._parse_response(response)
                result["provider_status"] = provider_status
                return result
            except Exception as exc:
                cloud_error = str(exc)
                provider_status["used_fallback"] = True
                provider_status["diagnostic"] = self._build_provider_diagnostic(exc, model)
                logger.warning("Cloud LLM failed (%s), trying Ollama: %s", model, exc)
        else:
            cloud_error = "No OPENROUTER_API_KEY or OPENAI_API_KEY configured"
            provider_status["active_provider"] = "ollama"
            provider_status["used_fallback"] = True
            logger.warning("Cloud LLM unavailable: %s", cloud_error)

        try:
            ollama = self._ollama_client()
            kwargs = {"model": self.settings.ollama_model, "messages": final_messages, "temperature": 0.3}
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"
            response = ollama.chat.completions.create(**kwargs)
            result = self._parse_response(response)
            provider_status["active_provider"] = "ollama"
            result["provider_status"] = provider_status
            if provider_status.get("diagnostic"):
                result["diagnostic"] = provider_status["diagnostic"]
            return result
        except Exception as exc:
            logger.error("Ollama also failed: %s", exc)
            diagnostic = provider_status.get("diagnostic") or {
                "category": "provider",
                "title": "No LLM provider available",
                "summary": "Neither the cloud provider nor the local Ollama fallback could complete the request.",
                "status_code": None,
                "error_type": None,
                "provider_code": None,
                "model": model,
                "provider": "fallback-chain",
                "message": cloud_error or "Cloud provider unavailable",
                "suggestions": [
                    "Configure a valid OpenRouter or OpenAI API key, or start Ollama locally.",
                    "Check that the selected model exists and the provider is reachable.",
                    "Retry after the local or cloud provider is healthy again.",
                ],
            }
            return {
                "role": "assistant",
                "content": self._format_diagnostic_message(diagnostic, str(exc)),
                "tool_calls": None,
                "usage": self.empty_usage(),
                "provider_status": {
                    **provider_status,
                    "active_provider": "unavailable",
                    "ollama_error": str(exc),
                    "diagnostic": diagnostic,
                },
                "diagnostic": diagnostic,
            }

    def generate(self, prompt: str, model: str | None = None) -> str:
        result = self.chat([{"role": "user", "content": prompt}], model=model)
        return result.get("content", "")

    def empty_usage(self) -> dict:
        return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    def merge_usage(self, *usages: dict | None) -> dict:
        merged = self.empty_usage()
        for usage in usages:
            if not usage:
                continue
            merged["prompt_tokens"] += int(usage.get("prompt_tokens", 0) or 0)
            merged["completion_tokens"] += int(usage.get("completion_tokens", 0) or 0)
            merged["total_tokens"] += int(usage.get("total_tokens", 0) or 0)
        return merged

    def _parse_response(self, response) -> dict:
        choice = response.choices[0]
        message = choice.message
        usage = getattr(response, "usage", None)
        result = {
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": None,
            "usage": {
                "prompt_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
                "completion_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
                "total_tokens": int(getattr(usage, "total_tokens", 0) or 0),
            },
        }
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
