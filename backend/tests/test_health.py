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
