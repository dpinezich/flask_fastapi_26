"""12-Factor configuration."""
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "notes-api"
    database_url: str = "sqlite:///./notes.db"
    # Deliberately WITHOUT a default: the app only starts with SECRET_KEY set
    # (via .env or env var) — real 12-Factor, no secret in the code.
    secret_key: SecretStr
    jwt_ttl_minutes: int = 15
    log_level: str = "INFO"
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    # mypy does not know about values from .env / the environment and misses secret_key.
    return Settings()  # type: ignore[call-arg]
