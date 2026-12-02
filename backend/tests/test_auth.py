"""Tests for authentication endpoints and protected route guards."""

from datetime import timedelta
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.user import User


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


def test_delete_current_account_cascades_all_data(
    api_client: TestClient,
    isolated_session_factory,
    monkeypatch,
) -> None:
    """Deleting /api/auth/me removes the user, investigations, and evidence records."""
    from app.schemas.ai import (
        AIAnalysisPayload,
        AIEvidenceItem,
        EvidenceClassification,
        OverallAssessment,
    )
    from app.schemas.search import SearchResultItem

    sample_src = SearchResultItem(
        title="National Science Foundation Data Archive",
        url="https://www.nsf.gov/statistics/indicators/",
        publisher="www.nsf.gov",
        snippet="Longitudinal public research expenditure surveys report annual institutional funding benchmarks since 1995.",
        published_at="2024-04-01",
    )
    monkeypatch.setattr(
        "app.services.investigation_service.search_claim",
        lambda *_args, **_kwargs: ("tavily", [sample_src]),
    )
    monkeypatch.setattr(
        "app.services.investigation_service.analyze_claim_evidence",
        lambda *_args, **_kwargs: (
            AIAnalysisPayload(
                summary="Retrieved survey source confirms annual institutional research benchmarks.",
                assessment=OverallAssessment.STRONGLY_SUPPORTED,
                limitations=["Snippets only."],
                evidence=[
                    AIEvidenceItem(
                        source_url=sample_src.url,
                        classification=EvidenceClassification.SUPPORTS,
                        extracted_text=sample_src.snippet,
                        explanation="Direct institutional statistical series.",
                    )
                ],
            ),
            {sample_src.url: sample_src},
        ),
    )

    reg = api_client.post(
        "/api/auth/register",
        json={
            "name": "Delete Me",
            "email": "delete.me@example.com",
            "password": "strongpassword123",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    created = api_client.post(
        "/api/investigations",
        headers=headers,
        json={"claim": "Public research funding surveys publish annual institutional benchmarks."},
    )
    assert created.status_code == 201

    deleted = api_client.delete("/api/auth/me", headers=headers)
    assert deleted.status_code == 204

    assert api_client.get("/api/auth/me", headers=headers).status_code == 401
    assert (
        api_client.post(
            "/api/auth/login",
            json={"email": "delete.me@example.com", "password": "strongpassword123"},
        ).status_code
        == 401
    )

    with isolated_session_factory() as db:
        assert db.scalars(select(User)).all() == []
        assert db.scalars(select(Investigation)).all() == []
        assert db.scalars(select(Evidence)).all() == []
