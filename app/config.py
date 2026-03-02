from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://localhost:5432/inboxpilot"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"

    # Anthropic
    ANTHROPIC_API_KEY: str = ""

    # AWS / SES
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    SES_FROM_ADDRESS: str = ""

    # Seed accounts (optional, for inbox placement testing)
    GMAIL_SEED_1_EMAIL: str = ""
    GMAIL_SEED_1_PASSWORD: str = ""
    OUTLOOK_SEED_1_EMAIL: str = ""
    OUTLOOK_SEED_1_PASSWORD: str = ""
    YAHOO_SEED_1_EMAIL: str = ""
    YAHOO_SEED_1_PASSWORD: str = ""

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8501"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
