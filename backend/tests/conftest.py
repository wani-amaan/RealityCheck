"""Shared pytest fixtures for isolated temporary SQLite database tests."""

from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.rate_limit import reset_rate_limiters
from app.db.database import Base, get_db
from app.main import app


@pytest.fixture(autouse=True)
def clear_rate_limiters():
    """Ensure sliding-window rate limiters start clean for every test."""
    reset_rate_limiters()
    yield
    reset_rate_limiters()


@pytest.fixture()
def isolated_session_factory(tmp_path: Path):
    """Create a fresh per-test SQLite database and override FastAPI's get_db dependency."""
    db_file = tmp_path / "test_realitycheck.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestingSessionLocal
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


@pytest.fixture()
def api_client(isolated_session_factory):
    """Yield a FastAPI TestClient wired to the isolated temporary SQLite database."""
    with TestClient(app) as test_client:
        yield test_client
