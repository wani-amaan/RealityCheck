"""Smoke tests for FastAPI app health and database connectivity."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint() -> None:
    """Verify /api/health returns 200 and SQLite connectivity."""
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert payload["service"] == "RealityCheck API"


def test_root_and_health_db_unavailable(monkeypatch) -> None:
    """Verify / metadata endpoint and /api/health 503 response on DB error."""
    with TestClient(app) as client:
        root_res = client.get("/")
        assert root_res.status_code == 200
        assert root_res.json()["name"] == "RealityCheck"
        monkeypatch.setattr("app.routers.health.check_db_connection", lambda: False)
        err_res = client.get("/api/health")
        assert err_res.status_code == 503
