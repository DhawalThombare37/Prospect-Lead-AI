"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration for the AI Lead Generation Agent backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env.local", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI Lead Generation Agent"
    app_env: str = "development"
    debug: bool = False

    secret_key: str = "dev-secret-key-change-in-production-min-32-chars"
    fernet_key: str = ""

    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    jwt_algorithm: str = "HS256"
    legacy_auth_enabled: bool = False
    neon_auth_base_url: str = ""
    neon_auth_jwks_url: str = ""

    database_url: str = "sqlite:///./leadgen_dev.db"
    redis_url: str = "redis://localhost:6379/0"
    task_runner: str = "fastapi"  # "celery" or "fastapi"

    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    rate_limit_per_minute: int = 60

    # AI / LLM settings
    llm_provider: str = "groq"
    llm_timeout_seconds: int = 25
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-sonnet-latest"

    # Lead providers
    default_lead_provider: str = "github"
    github_token: str = ""
    pdl_api_key: str = ""
    hunter_api_key: str = ""
    prospeo_api_key: str = ""

    @field_validator("database_url", mode="before")
    @classmethod
    def use_psycopg_driver_for_postgres(cls, value: str) -> str:
        """Normalize standard PostgreSQL URLs for the installed psycopg 3 driver."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                value = f"postgresql://{value[len('postgres://'):]}"
            if value.startswith("postgresql://"):
                return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
