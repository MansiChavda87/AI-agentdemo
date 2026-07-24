from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "NightMule Agent Board"
    debug: bool = False
    database_url: str = "sqlite:///./nightmule.db"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:8b"
    ollama_timeout_seconds: int = 60
    frontend_url: str = "http://localhost:5173"
    max_agent_attempts: int = 4
    workspace_root: str = "./workspaces"
    testing: bool = False
    web_search_timeout_seconds: int = 8
    web_fetch_timeout_seconds: int = 5
    web_user_agent: str = "NightMuleAgentBoard/3.0"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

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
