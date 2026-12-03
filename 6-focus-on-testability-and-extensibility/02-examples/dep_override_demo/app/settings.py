"""Real settings: in production the values come from env variables / .env."""
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    smtp_host: str = "smtp.example.com"
    api_key: SecretStr = SecretStr("prod-key-keep-secret")
    feature_welcome_mail: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
