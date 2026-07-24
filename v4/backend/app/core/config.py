from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _resolve_v4_root() -> Path:
    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "backend").exists() and (parent / "frontend").exists():
            return parent
    return current.parents[2]


def _resolve_repo_root(v4_root: Path) -> Path:
    parent = v4_root.parent
    if (parent / ".git").exists() or (parent / "README.md").exists():
        return parent
    return v4_root


V4_ROOT = _resolve_v4_root()
REPO_ROOT = _resolve_repo_root(V4_ROOT)


class Settings(BaseSettings):
    app_name: str = "NightMule Agent Board"
    debug: bool = False
    database_url: str = "sqlite:///./nightmule.db"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:8b"
    ollama_timeout_seconds: int = 60
    openai_agent_model: str = "openai/gpt-4o-mini"
    openai_api_key: str | None = None
    openai_base_url: str | None = None
    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    frontend_url: str = "http://localhost:5173"
    max_agent_attempts: int = 4
    workspace_root: str = "./workspaces"
    testing: bool = False
    web_search_timeout_seconds: int = 8
    web_fetch_timeout_seconds: int = 5
    web_user_agent: str = "NightMuleAgentBoard/3.0"

    model_config = SettingsConfigDict(
        env_file=(str(V4_ROOT / "backend" / ".env"), str(REPO_ROOT / ".env")),
        extra="ignore",
    )

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value: object) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "yes", "on", "debug"}:
                return True
            if normalized in {"0", "false", "no", "off", "release"}:
                return False
        return False

    @property
    def workspace_root_path(self) -> Path:
        return Path(self.workspace_root).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
