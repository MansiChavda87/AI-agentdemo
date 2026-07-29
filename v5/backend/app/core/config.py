from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI-Agent Demo v5"
    debug: bool = False
    database_url: str = "sqlite:///./nightmule.db"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:8b"
    ollama_timeout_seconds: int = 60
    openai_api_key: str | None = None
    openai_base_url: str | None = None
    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    agent_model: str = "nvidia/nemotron-3-ultra-550b-a55b:free"
    frontend_url: str = "http://localhost:5173"
    workspace_root: str = "./workspaces"
    testing: bool = False
    web_search_timeout_seconds: int = 8
    web_fetch_timeout_seconds: int = 5
    web_user_agent: str = "AIAgentDemo/5.0"
    max_agent_attempts: int = 4

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def workspace_root_path(self) -> Path:
        return Path(self.workspace_root).resolve()

    @property
    def effective_api_key(self) -> str | None:
        return self.openai_api_key or self.openrouter_api_key

    @property
    def effective_base_url(self) -> str | None:
        if self.openai_api_key:
            return self.openai_base_url
        if self.openrouter_api_key:
            return self.openrouter_base_url
        return None

    @property
    def using_openrouter(self) -> bool:
        return bool(self.openrouter_api_key) and not bool(self.openai_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
