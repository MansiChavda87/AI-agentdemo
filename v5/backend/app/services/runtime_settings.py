"""Runtime-selectable model settings for v5."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.config import get_settings

_STATE_FILE = Path("./runtime_settings.json")

AVAILABLE_MODELS: list[dict[str, str]] = [
    {
        "id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "label": "NVIDIA Nemotron 3 Ultra (free)",
        "provider": "OpenRouter",
        "kind": "cloud",
        "pricing": "free",
        "input_types": "text, pdf_text, docx_text, markdown_text, txt_text",
        "vision": "no",
        "best_for": "research, planning, orchestration",
    },
    {
        "id": "openai/gpt-4o-mini",
        "label": "OpenAI GPT-4o Mini",
        "provider": "OpenRouter/OpenAI",
        "kind": "cloud",
        "pricing": "paid",
        "input_types": "text, image, pdf_text, docx_text, markdown_text, txt_text",
        "vision": "yes",
        "best_for": "general chat, lightweight vision, mixed tasks",
    },
    {
        "id": "openai/gpt-4o",
        "label": "OpenAI GPT-4o",
        "provider": "OpenRouter/OpenAI",
        "kind": "cloud",
        "pricing": "paid",
        "input_types": "text, image, pdf_text, docx_text, markdown_text, txt_text",
        "vision": "yes",
        "best_for": "high-quality reasoning, vision, multimodal tasks",
    },
    {
        "id": "anthropic/claude-3.5-sonnet",
        "label": "Claude 3.5 Sonnet",
        "provider": "OpenRouter",
        "kind": "cloud",
        "pricing": "paid",
        "input_types": "text, image, pdf_text, docx_text, markdown_text, txt_text",
        "vision": "yes",
        "best_for": "writing, analysis, coding, multimodal review",
    },
    {
        "id": "google/gemini-2.0-flash-001",
        "label": "Gemini 2.0 Flash",
        "provider": "OpenRouter",
        "kind": "cloud",
        "pricing": "paid",
        "input_types": "text, image, pdf_text, docx_text, markdown_text, txt_text",
        "vision": "yes",
        "best_for": "fast multimodal work, broad general tasks",
    },
    {
        "id": "qwen3:8b",
        "label": "Qwen3 8B",
        "provider": "Ollama",
        "kind": "local",
        "pricing": "local",
        "input_types": "text, pdf_text, docx_text, markdown_text, txt_text",
        "vision": "no",
        "best_for": "local fallback, basic text tasks",
    },
]


def _default_model() -> str:
    return get_settings().agent_model


def _is_valid_model(model: str) -> bool:
    return any(item["id"] == model for item in AVAILABLE_MODELS)


def _read_state() -> dict[str, Any]:
    if not _STATE_FILE.exists():
        return {"active_model": _default_model()}
    try:
        data = json.loads(_STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"active_model": _default_model()}
    active_model = data.get("active_model", _default_model())
    if not _is_valid_model(active_model):
        active_model = _default_model()
    return {"active_model": active_model}


def _write_state(state: dict[str, Any]) -> None:
    _STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def get_active_model() -> str:
    return str(_read_state().get("active_model", _default_model()))


def set_active_model(model: str) -> dict[str, Any]:
    if not _is_valid_model(model):
        raise ValueError(f"Unknown model: {model}")
    state = {"active_model": model}
    _write_state(state)
    return get_model_settings()


def get_model_settings() -> dict[str, Any]:
    active_model = get_active_model()
    return {
        "active_model": active_model,
        "available_models": AVAILABLE_MODELS,
    }
