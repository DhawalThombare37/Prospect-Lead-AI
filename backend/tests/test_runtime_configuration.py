from types import SimpleNamespace

from app.ai import factory
from app.ai.groq_client import GroqLLMClient
from app.config import Settings
from sqlalchemy import create_engine


def test_debug_is_disabled_by_default() -> None:
    settings = Settings(_env_file=None)

    assert settings.debug is False


def test_settings_normalize_neon_postgres_urls() -> None:
    settings = Settings(
        database_url="postgresql://user:pass@ep-example.neon.tech/db?sslmode=require",
        _env_file=None,
    )

    assert settings.database_url == "postgresql+psycopg://user:pass@ep-example.neon.tech/db?sslmode=require"
    engine = create_engine(settings.database_url)
    assert engine.dialect.name == "postgresql"
    assert engine.dialect.driver == "psycopg"
    engine.dispose()


def test_groq_provider_does_not_fall_back_to_local_rules(
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        factory,
        "get_settings",
        lambda: SimpleNamespace(
            llm_provider="groq",
            groq_api_key="test-key",
            groq_model="test-model",
            llm_timeout_seconds=5,
        ),
    )

    assert isinstance(factory.get_llm_client(), GroqLLMClient)
