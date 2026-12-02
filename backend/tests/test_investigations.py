"""Tests for dashboard, investigation CRUD, pagination, filtering, and ownership."""

from fastapi.testclient import TestClient
import pytest

from app.schemas.ai import AIAnalysisPayload
from app.schemas.search import SearchResultItem


@pytest.fixture()
def client(api_client: TestClient, monkeypatch: pytest.MonkeyPatch):
    """Provide an isolated TestClient with mocked search and AI services."""
    mock_source = SearchResultItem(
        title="Mock Energy & Climate Data",
        url="https://example.org/energy-2024",
        publisher="example.org",
        snippet="Retrieved snippet reporting global solar electricity generation growth.",
        published_at="2024-05-01",
    )
    mock_ai = AIAnalysisPayload.model_validate(
        {
            "summary": "Retrieved source snippet reports year-over-year solar growth.",
            "assessment": "Partially supported",
            "limitations": ["Only one summary snippet was evaluated in this test mock."],
            "evidence": [
                {
                    "source_url": "https://example.org/energy-2024",
                    "classification": "supports",
                    "extracted_text": mock_source.snippet,
                    "explanation": "Directly reports solar generation growth.",
                }
            ],
        }
    )

    monkeypatch.setattr(
        "app.services.investigation_service.search_claim",
        lambda *_args, **_kwargs: ("tavily-mock", [mock_source]),
    )
    monkeypatch.setattr(
        "app.services.investigation_service.analyze_claim_evidence",
        lambda *_args, **_kwargs: (mock_ai, {mock_source.url: mock_source}),
    )

    return api_client


def _register_and_headers(client: TestClient, name: str, email: str) -> dict[str, str]:
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "strongpassword123"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_list_dashboard_and_delete_investigation(client: TestClient) -> None:
    """Authenticated user can create, fetch dashboard, filter history, and delete."""
    headers = _register_and_headers(client, "User One", "one@example.com")

    create_res = client.post(
        "/api/investigations",
        headers=headers,
        json={
            "claim": "Global solar electricity generation grew in 2024 compared to 2023.",
            "category": "Climate & Energy",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["original_claim"].startswith("Global solar")
    assert created["category"] == "Climate & Energy"
    assert created["status"] == "completed"
    assert created["assessment"] == "Partially supported"
    assert len(created["evidence_items"]) == 1

    dash_res = client.get("/api/dashboard", headers=headers)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_investigations"] == 1
    assert len(dash["recent_investigations"]) == 1

    list_res = client.get("/api/investigations?q=solar&page=1&page_size=10", headers=headers)
    assert list_res.status_code == 200
    history = list_res.json()
    assert history["total"] == 1
    assert history["items"][0]["id"] == created["id"]

    del_res = client.delete(f"/api/investigations/{created['id']}", headers=headers)
    assert del_res.status_code == 204

    after_del = client.get(f"/api/investigations/{created['id']}", headers=headers)
    assert after_del.status_code == 404


def test_user_ownership_enforced(client: TestClient) -> None:
    """User B cannot view or delete User A's investigation."""
    headers_a = _register_and_headers(client, "User A", "usera@example.com")
    headers_b = _register_and_headers(client, "User B", "userb@example.com")

    create_res = client.post(
        "/api/investigations",
        headers=headers_a,
        json={"claim": "Global solar electricity generation grew across utility grids."},
    )
    assert create_res.status_code == 201
    inv_id = create_res.json()["id"]

    get_b = client.get(f"/api/investigations/{inv_id}", headers=headers_b)
    assert get_b.status_code == 403

    del_b = client.delete(f"/api/investigations/{inv_id}", headers=headers_b)
    assert del_b.status_code == 403

    list_b = client.get("/api/investigations", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json()["total"] == 0


def test_unauthenticated_investigation_routes_rejected(client: TestClient) -> None:
    """Protected dashboard and investigation endpoints reject unauthenticated calls."""
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/investigations").status_code == 401
    assert (
        client.post(
            "/api/investigations",
            json={"claim": "Some factual claim longer than ten chars."},
        ).status_code
        == 401
    )


def test_detail_evidence_fields_invalid_id_and_cascade_delete(
    client: TestClient,
) -> None:
    """Detail endpoint returns structured evidence fields, handles invalid IDs, and deletes cleanly."""
    headers = _register_and_headers(client, "Detail User", "detail@example.com")

    create_res = client.post(
        "/api/investigations",
        headers=headers,
        json={
            "claim": "Global solar electricity generation grew in 2024 compared to 2023.",
            "category": "Climate & Energy",
        },
    )
    assert create_res.status_code == 201
    inv_id = create_res.json()["id"]

    detail_res = client.get(f"/api/investigations/{inv_id}", headers=headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["limitations"] == [
        "Only one summary snippet was evaluated in this test mock."
    ]
    assert len(detail["evidence_items"]) == 1
    ev = detail["evidence_items"][0]
    assert ev["title"] == "Mock Energy & Climate Data"
    assert ev["publisher"] == "example.org"
    assert ev["url"] == "https://example.org/energy-2024"
    assert ev["published_at"] == "2024-05-01"
    assert ev["classification"] == "supports"
    assert ev["source_tier"] == "general_web"
    assert ev["document_type"] == "web_article"
    assert ev["jurisdiction"] == "international"
    assert "solar electricity generation" in ev["extracted_text"]
    assert "Directly reports" in ev["explanation"]

    scoped_res = client.post(
        "/api/investigations",
        headers=headers,
        json={
            "claim": "Global solar electricity generation grew in 2024 compared to 2023.",
            "jurisdiction_focus": "india",
            "source_mode": "primary_only",
            "search_depth": "comprehensive",
            "days": 365,
        },
    )
    assert scoped_res.status_code == 201
    scoped_del = client.delete(f"/api/investigations/{scoped_res.json()['id']}", headers=headers)
    assert scoped_del.status_code == 204

    bad_id_res = client.get("/api/investigations/not-an-id", headers=headers)
    assert bad_id_res.status_code == 422

    del_res = client.delete(f"/api/investigations/{inv_id}", headers=headers)
    assert del_res.status_code == 204
    assert client.get(f"/api/investigations/{inv_id}", headers=headers).status_code == 404


def test_long_claim_up_to_5000_characters(client: TestClient) -> None:
    """Claims up to 5,000 characters are accepted; >5,000 characters are rejected with 422."""
    headers = _register_and_headers(client, "Long Claim User", "longclaim@example.com")

    valid_long_claim = ("Solar generation grew globally in 2024. " * 125).strip()
    assert 4500 <= len(valid_long_claim) <= 5000

    ok_res = client.post(
        "/api/investigations",
        headers=headers,
        json={"claim": valid_long_claim, "category": "Climate & Energy"},
    )
    assert ok_res.status_code == 201
    assert len(ok_res.json()["original_claim"]) == len(valid_long_claim)

    too_long_claim = "a" * 5001
    err_res = client.post(
        "/api/investigations",
        headers=headers,
        json={"claim": too_long_claim},
    )
    assert err_res.status_code == 422

    whitespace_res = client.post(
        "/api/investigations",
        headers=headers,
        json={"claim": "            "},
    )
    assert whitespace_res.status_code == 422

    dash = client.get("/api/dashboard", headers=headers).json()
    assert dash["total_investigations"] == 1
    assert dash["completed_investigations"] == 1
