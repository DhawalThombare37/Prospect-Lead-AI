"""Shared pytest fixtures using isolated in-memory/temp SQLite database."""

import os
from collections.abc import Generator

# Configure isolated test environment BEFORE importing app modules
os.environ["DATABASE_URL"] = "sqlite:///./test_leadgen.db"
os.environ["LLM_PROVIDER"] = "local_rules"
os.environ["TASK_RUNNER"] = "fastapi"
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-characters-long"
os.environ["FERNET_KEY"] = ""
os.environ["LEGACY_AUTH_ENABLED"] = "true"
os.environ["NEON_AUTH_BASE_URL"] = "https://auth.example.test/neondb/auth"
os.environ["NEON_AUTH_JWKS_URL"] = (
    "https://auth.example.test/neondb/auth/.well-known/jwks.json"
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models.user import User
from app.security import hash_password

TEST_ENGINE = create_engine(
    "sqlite:///./test_leadgen.db",
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(
    bind=TEST_ENGINE,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    """Recreate schema cleanly for each test."""
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Provide a clean SQLAlchemy session."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def sample_user(db_session: Session) -> User:
    """Create a test user in the database."""
    user = User(
        email="tester@example.com",
        password_hash=hash_password("StrongPass123!"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient backed by the isolated test DB session."""

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
