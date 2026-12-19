"""Pytest fixtures for isolated database and FastAPI TestClient."""

from collections.abc import Generator
import os
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.base import Base
from app.main import create_app
import app.models  # noqa: F401
from app.seed.demo_data import seed_demo_data


TEST_ADMIN_USER = "test-admin"
TEST_ADMIN_PASSWORD = "correct horse battery staple"
TEST_SERVICE_KEY = "test-service-key-0123456789"


@pytest.fixture(autouse=True)
def auth_env(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    """Configure admin auth for every test and reset the cached settings around it."""
    monkeypatch.setenv("ADMIN_USERNAME", TEST_ADMIN_USER)
    monkeypatch.setenv("ADMIN_PASSWORD", TEST_ADMIN_PASSWORD)
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", "")
    monkeypatch.setenv("JWT_SECRET", "x" * 48)
    monkeypatch.setenv("SERVICE_API_KEY", TEST_SERVICE_KEY)
    get_settings.cache_clear()
    from app.api.v1 import auth as auth_module

    auth_module._failures.clear()
    yield
    get_settings.cache_clear()


@pytest.fixture()
def db_session(tmp_path: Path) -> Generator[Session, None, None]:
    """Provide an isolated database session per test."""
    test_db_url = os.getenv("TEST_DATABASE_URL")
    if test_db_url:
        engine = create_engine(test_db_url, pool_pre_ping=True)
    else:
        db_file = tmp_path / "test_estatepilot.db"
        engine = create_engine(
            f"sqlite:///{db_file}",
            connect_args={"check_same_thread": False},
        )

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def seeded_db(db_session: Session) -> Session:
    """Provide a database session pre-populated with Skyline Realty demo data."""
    seed_demo_data(db_session)
    return db_session


@pytest.fixture()
def client(seeded_db: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the seeded isolated database."""
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield seeded_db

    app.dependency_overrides[get_db] = override_get_db
    token, _ = create_access_token(get_settings(), TEST_ADMIN_USER)
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def anon_client(seeded_db: Session) -> Generator[TestClient, None, None]:
    """TestClient with NO credentials, for auth tests."""
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield seeded_db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
