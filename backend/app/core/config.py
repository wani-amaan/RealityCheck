"""Application configuration loaded from environment variables."""

from functools import lru_cache
import secrets
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized settings for RealityCheck backend."""

    app_name: str = "RealityCheck API"
    app_version: str = "1.0.0"
    database_url: str = "sqlite:///./realitycheck.db"
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    ai_api_key: str = ""
    gemini_api_key: str = ""
    ai_model: str = "gpt-4o-mini"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_timeout_seconds: float = 25.0
    gemini_search_model: str = "gemini-flash-lite-latest"
    search_api_key: str = ""
    search_provider: str = "tavily"
    search_timeout_seconds: float = 15.0
    enable_search_fallback: bool = True
    enable_wikipedia_fallback: bool = True
    enable_ai_fallback: bool = True
    enable_academic_apis: bool = True
    enable_jurisdiction_boost: bool = True
    frontend_url: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
