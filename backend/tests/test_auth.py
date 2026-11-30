"""Tests for authentication endpoints and protected route guards."""

from datetime import timedelta
from fastapi.testclient import TestClient

from app.core.security import create_access_token


def test_register_and_get_me(api_client: TestClient) -> None:
    """User can register, receive a JWT token, and fetch /api/auth/me."""
    register_res = api_client.post(
        "/api/auth/register",
        json={
            "name": "Ada Lovelace",
            "email": "ada@example.com",
            "password": "strongpassword123",
        },
    )
    assert register_res.status_code == 201
    data = register_res.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"]["email"] == "ada@example.com"
    assert "password_hash" not in data["user"]

    me_res = api_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["name"] == "Ada Lovelace"
    assert me_res.json()["email"] == "ada@example.com"


def test_register_duplicate_email_rejected(api_client: TestClient) -> None:
    """Registering a second account with the same email returns 409 Conflict."""
    payload = {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "password": "strongpassword123",
    }
    first = api_client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    duplicate = api_client.post("/api/auth/register", json=payload)
    assert duplicate.status_code == 409


def test_login_valid_and_invalid_credentials(api_client: TestClient) -> None:
    """Login succeeds with valid password and rejects wrong password with 401."""
    api_client.post(
        "/api/auth/register",
        json={
            "name": "Grace Hopper",
            "email": "grace@example.com",
            "password": "compilerpassword1",
        },
    )

    good_login = api_client.post(
        "/api/auth/login",
        json={"email": "grace@example.com", "password": "compilerpassword1"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["access_token"]

    bad_login = api_client.post(
        "/api/auth/login",
        json={"email": "grace@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401


def test_protected_me_requires_valid_token(api_client: TestClient) -> None:
    """Unauthenticated or tampered token requests to /api/auth/me return 401."""
    missing = api_client.get("/api/auth/me")
    assert missing.status_code == 401

    invalid = api_client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert invalid.status_code == 401

    expired_token = create_access_token(subject=1, expires_delta=timedelta(minutes=-5))
    expired = api_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired.status_code == 401


def test_login_rate_limit_returns_429_with_retry_after(api_client: TestClient) -> None:
    """Bursting past the login sliding window limit returns 429 Too Many Requests."""
    for _ in range(30):
        res = api_client.post(
            "/api/auth/login",
            json={"email": "missing@example.com", "password": "not-a-valid-password"},
        )
        assert res.status_code == 401

    limited = api_client.post(
        "/api/auth/login",
        json={"email": "missing@example.com", "password": "not-a-valid-password"},
    )
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1
    assert "Too many requests" in limited.json()["detail"]
