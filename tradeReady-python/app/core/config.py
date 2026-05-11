from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # API keys are optional at import-time so the app can boot (e.g. /health).
    # Services validate presence when they actually run.
    GOOGLE_SEARCH_API_KEY: str | None = None
    GOOGLE_SEARCH_CX: str | None = None
    GEMINI_API_KEY: str | None = None
    SERPAPI_KEY: str | None = None
    REMOVE_BG_API_KEY: str | None = None
    DEBUG: bool = False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

