"""Tests for search retrieval, URL validation, fallbacks, and /api/search."""

import json
from fastapi.testclient import TestClient
import httpx
import pytest

from app.core.config import Settings
from app.services.search_service import (
    SearchConfigurationError,
    SearchProviderError,
    canonicalize_url,
    normalize_and_deduplicate,
    search_claim,
)


def test_duplicate_url_filtering_and_invalid_items() -> None:
    """Duplicate URLs (www/trailing slash/UTM params) and invalid entries are filtered out."""
    raw_items = [
        {
            "title": "Primary IEA Solar Report",
            "url": "https://www.iea.org/reports/solar-pv/?utm_source=newsletter",
            "snippet": "Global solar PV generation expanded rapidly across utility and rooftop deployments.",
            "published_at": "2024-05-01",
        },
        {
            "title": "Duplicate IEA Solar Report",
            "url": "https://iea.org/reports/solar-pv",
            "snippet": "Duplicate entry with canonical match after stripping www and tracking parameters.",
            "published_at": "2024-05-01",
        },
        {
            "title": "Bad Javascript URL",
            "url": "javascript:alert(1)",
            "snippet": "Should never pass URL scheme validation.",
        },
        {
            "title": "Too Short Snippet",
            "url": "https://example.org/short",
            "snippet": "Too short.",
        },
        {
            "title": "Ember Electricity Review",
            "url": "https://ember-climate.org/insights/research/global-electricity-review-2024/",
            "snippet": "Solar generation accounted for a record share of global electricity growth in 2023.",
            "published_at": "2024-05-08",
        },
    ]

    results = normalize_and_deduplicate(raw_items, limit=7)
    assert len(results) == 2
    assert results[0].publisher == "iea.org"
    assert results[1].publisher == "ember-climate.org"
    assert canonicalize_url("javascript:alert(1)") is None
    assert canonicalize_url("http://127.0.0.1:8000/admin") is None
    assert canonicalize_url("http://169.254.169.254/latest/meta-data/") is None
    assert canonicalize_url("http://localhost:3000/secret") is None


def test_tavily_search_success_with_mock_transport() -> None:
    """TEST MOCK: Verifies Tavily request formatting, parsing, and deduplication."""

    def mock_handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://api.tavily.com/search"
        body = json.loads(request.content.decode("utf-8"))
        assert body["query"] == "Global solar generation 2023"
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Ember Global Electricity Review",
                        "url": "https://ember-climate.org/review-2024",
                        "content": "Global solar electricity generation grew significantly in 2023 according to Ember.",
                        "published_date": "2024-05-08",
                    },
                    {
                        "title": "Duplicate Ember Entry",
                        "url": "https://www.ember-climate.org/review-2024/",
                        "content": "Duplicate URL should be deduplicated automatically by search service.",
                        "published_date": "2024-05-08",
                    },
                ]
            },
        )

    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    provider, results = search_claim(
        "Global solar generation 2023",
        settings=settings,
        transport=httpx.MockTransport(mock_handler),
    )
    assert provider == "tavily"
    assert len(results) == 1
    assert results[0].publisher == "ember-climate.org"
    assert results[0].published_at == "2024-05-08"


def test_brave_search_success_with_mock_transport() -> None:
    """TEST MOCK: Verifies Brave Search request headers and result normalization."""

    def mock_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.search.brave.com"
        assert request.headers.get("X-Subscription-Token") == "BSA-test-mock-key"
        return httpx.Response(
            200,
            json={
                "web": {
                    "results": [
                        {
                            "title": "Nature Climate Study",
                            "url": "https://www.nature.com/articles/example",
                            "description": "Peer-reviewed climate measurement summary retrieved via Brave Search.",
                            "page_age": "2024-03-14",
                        }
                    ]
                }
            },
        )

    settings = Settings(_env_file=None, search_api_key="BSA-test-mock-key", search_provider="brave")
    provider, results = search_claim(
        "Climate measurement summary",
        settings=settings,
        transport=httpx.MockTransport(mock_handler),
    )
    assert provider == "brave"
    assert len(results) == 1
    assert results[0].publisher == "nature.com"
    assert results[0].published_at == "2024-03-14"


def test_search_missing_key_raises_configuration_error() -> None:
    """Missing SEARCH_API_KEY raises SearchConfigurationError when fallback is disabled."""
    settings = Settings(_env_file=None, search_api_key="your_search_api_key", enable_search_fallback=False)
    with pytest.raises(SearchConfigurationError):
        search_claim("Global solar generation 2023", settings=settings)


def test_search_provider_timeout_and_http_errors() -> None:
    """TEST MOCK: Timeout and HTTP 502 from primary search raise SearchProviderError when fallback is disabled."""

    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out")

    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    with pytest.raises(SearchProviderError, match="timed out"):
        search_claim(
            "Global solar generation 2023",
            settings=settings,
            transport=httpx.MockTransport(timeout_handler),
            allow_fallback=False,
        )

    def error_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(502, json={"error": "upstream down"})

    with pytest.raises(SearchProviderError, match="HTTP 502"):
        search_claim(
            "Global solar generation 2023",
            settings=settings,
            transport=httpx.MockTransport(error_handler),
            allow_fallback=False,
        )


def test_tavily_429_falls_back_to_gemini_grounding() -> None:
    """TEST MOCK: When Tavily returns 429 quota exceeded, search falls back to Gemini Search Grounding."""
    called_hosts: list[str] = []

    def mock_handler(request: httpx.Request) -> httpx.Response:
        called_hosts.append(request.url.host)
        if request.url.host == "api.tavily.com":
            return httpx.Response(429, json={"detail": "quota exceeded"})
        if request.url.host == "generativelanguage.googleapis.com":
            body = json.loads(request.content.decode("utf-8"))
            assert body.get("tools") == [{"googleSearch": {}}]
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": "Solar capacity expanded rapidly worldwide in 2024 according to IEA and Ember data."
                                    }
                                ]
                            },
                            "groundingMetadata": {
                                "groundingChunks": [
                                    {
                                        "web": {
                                            "uri": "https://www.iea.org/reports/renewables-2024",
                                            "title": "IEA Renewables 2024",
                                        }
                                    },
                                    {
                                        "web": {
                                            "uri": "https://ember-climate.org/insights/solar-2024",
                                            "title": "Ember Solar Analysis 2024",
                                        }
                                    },
                                ],
                                "groundingSupports": [
                                    {
                                        "segment": {
                                            "text": "IEA reports record utility-scale solar PV additions across major grids in 2024."
                                        },
                                        "groundingChunkIndices": [0],
                                    }
                                ],
                            },
                        }
                    ]
                },
            )
        raise AssertionError(f"Unexpected host: {request.url.host}")

    settings = Settings(_env_file=None, 
        search_api_key="tvly-test-mock-key",
        search_provider="tavily",
        gemini_api_key="AIza-test-gemini-key",
    )
    provider, results = search_claim(
        "Global solar capacity expanded in 2024",
        settings=settings,
        transport=httpx.MockTransport(mock_handler),
    )
    assert provider == "gemini-grounding"
    assert called_hosts == ["api.tavily.com", "generativelanguage.googleapis.com"]
    assert len(results) == 2
    assert results[0].publisher == "iea.org"
    assert "record utility-scale solar PV additions" in results[0].snippet


def test_tavily_and_gemini_exhausted_falls_back_to_wikipedia() -> None:
    """TEST MOCK: When both Tavily and Gemini hit 429 token/quota limits, search falls back to Wikipedia."""
    called_hosts: list[str] = []

    def mock_handler(request: httpx.Request) -> httpx.Response:
        called_hosts.append(request.url.host)
        if request.url.host == "api.tavily.com":
            return httpx.Response(429, json={"error": "tavily quota exhausted"})
        if request.url.host == "generativelanguage.googleapis.com":
            return httpx.Response(429, json={"error": "gemini quota exhausted"})
        if request.url.host == "en.wikipedia.org":
            return httpx.Response(
                200,
                json={
                    "query": {
                        "pages": {
                            "27742": {
                                "pageid": 27742,
                                "index": 1,
                                "title": "Solar power",
                                "fullurl": "https://en.wikipedia.org/wiki/Solar_power",
                                "touched": "2026-11-20T12:00:00Z",
                                "extract": "Solar power is the conversion of energy from sunlight into electricity, either directly using photovoltaics or indirectly using concentrated solar power.",
                            }
                        }
                    }
                },
            )
        raise AssertionError(f"Unexpected host: {request.url.host}")

    settings = Settings(_env_file=None, 
        search_api_key="tvly-test-mock-key",
        search_provider="tavily",
        gemini_api_key="AIza-test-gemini-key",
    )
    provider, results = search_claim(
        "Does solar power convert sunlight into electricity?",
        settings=settings,
        transport=httpx.MockTransport(mock_handler),
    )
    assert provider == "wikipedia-fallback"
    assert called_hosts == [
        "api.tavily.com",
        "generativelanguage.googleapis.com",
        "en.wikipedia.org",
    ]
    assert len(results) == 1
    assert results[0].url == "https://en.wikipedia.org/wiki/Solar_power"
    assert results[0].publisher == "en.wikipedia.org"
    assert results[0].published_at == "2026-11-20"



def test_search_endpoint_requires_auth_and_handles_missing_key(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """POST /api/search requires auth and returns 400 when SEARCH_API_KEY is unset."""
    monkeypatch.setattr(
        "app.routers.search.search_claim",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            SearchConfigurationError("SEARCH_API_KEY is not configured.")
        ),
    )

    unauth = api_client.post("/api/search", json={"query": "Global solar power 2023"})
    assert unauth.status_code == 401

    reg = api_client.post(
        "/api/auth/register",
        json={
            "name": "Search Tester",
            "email": "search@example.com",
            "password": "strongpassword123",
        },
    )
    token = reg.json()["access_token"]
    res = api_client.post(
        "/api/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"query": "Global solar power 2023"},
    )
    assert res.status_code == 400


def test_long_search_query_bounded_for_provider() -> None:
    """TEST MOCK: Claims up to 5,000 chars are compactly bounded for Tavily/Brave query limits."""
    captured_queries: list[str] = []

    def mock_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_queries.append(body["query"])
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Long Claim Verification Source",
                        "url": "https://example.org/long-claim-report",
                        "content": "Retrieved evidence snippet for a detailed multi-paragraph factual claim.",
                    }
                ]
            },
        )

    long_claim = " ".join(["Global solar capacity expanded significantly in 2024 across utility grids."] * 35)
    assert len(long_claim) > 2000

    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    provider, results = search_claim(
        long_claim,
        settings=settings,
        transport=httpx.MockTransport(mock_handler),
    )
    assert provider == "tavily"
    assert len(results) == 1
    assert len(captured_queries) == 1
    assert len(captured_queries[0]) <= 380
    assert not captured_queries[0].endswith(" ")


def test_cross_domain_duplicate_paper_deduplicated_by_doi_and_title() -> None:
    """Same study hosted on two repositories/mirrors is deduplicated by DOI and normalized title."""
    raw_items = [
        {
            "title": "Longitudinal effects of urban tree canopy on summer heat islands | Journal of Urban Ecology",
            "url": "https://link.springer.com/article/10.1007/s10980-024-01800-1",
            "snippet": "Observational study evaluating surface cooling across 40 metropolitan areas.",
        },
        {
            "title": "Longitudinal effects of urban tree canopy on summer heat islands",
            "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC9999999",
            "snippet": "Identical peer-reviewed manuscript indexed on PubMed Central mirror.",
        },
        {
            "title": "Urban heat island mitigation overview | NOAA",
            "url": "https://www.noaa.gov/climate/urban-heat-mitigation",
            "snippet": "NOAA summary of urban surface temperature trends and vegetation cover.",
        },
    ]

    results = normalize_and_deduplicate(raw_items, limit=7)
    assert len(results) == 2
    assert results[0].publisher == "link.springer.com"
    assert results[1].publisher == "noaa.gov"


def test_long_multi_sentence_claim_preserves_years_and_key_terms() -> None:
    """Long multi-sentence claims split into compact sub-queries preserving years and balancing retrieval."""
    captured: list[str] = []

    def mock_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        idx = len(captured) + 1
        captured.append(body["query"])
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": f"WHO Global Vaccination Coverage Report Part {idx}",
                        "url": f"https://www.who.int/data/immunization-{idx}",
                        "content": "Historical immunization coverage data comparing 2012 and 2022 global totals.",
                    }
                ]
            },
        )

    long_claim = (
        "Between 2012 and 2022, global childhood immunization rates recovered slowly in several regions, "
        "however routine clinic visits remained uneven across low-income districts. "
        "Therefore, regional immunization figures between 2012 and 2022 require disaggregation by rural and urban access."
    )
    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    _provider, results = search_claim(
        long_claim, settings=settings, transport=httpx.MockTransport(mock_handler)
    )

    assert len(captured) == 2
    combined = " ".join(captured)
    assert "2012" in combined
    assert "2022" in combined
    assert all("therefore" not in q.lower() and "however" not in q.lower() for q in captured)
    assert all(len(q) <= 260 for q in captured)
    assert len(results) == 2


def test_publisher_diversity_caps_single_domain_and_backfills() -> None:
    """Diversity cap prevents one domain from crowding out other sources while backfilling if needed."""
    raw_items = [
        {
            "title": f"Agency Report {i}",
            "url": f"https://www.iea.org/report-{i}",
            "snippet": "Detailed empirical dataset covering multi-year sector trends.",
        }
        for i in range(4)
    ] + [
        {
            "title": "University Peer Study",
            "url": "https://nature.com/articles/study-1",
            "snippet": "Peer-reviewed comparative analysis across multiple countries.",
        },
        {
            "title": "Government Registry Data",
            "url": "https://data.gov/transport/stats",
            "snippet": "Official annual vehicle registration statistics by powertrain.",
        },
    ]

    balanced = normalize_and_deduplicate(raw_items, limit=4, max_per_publisher=2)
    assert len(balanced) == 4
    publishers = [item.publisher for item in balanced]
    assert publishers.count("iea.org") == 2
    assert "nature.com" in publishers
    assert "data.gov" in publishers


def test_historical_years_and_two_letter_acronyms_preserved() -> None:
    """Two-letter uppercase acronyms (US/UK/EU/EV) and historical years (1776/1815) are preserved."""
    from app.services.search_service import _build_provider_search_query, extract_keywords

    claim = (
        "Following the 1763 Treaty of Paris and the 1815 Battle of Waterloo, UK and US legal scholars "
        "debated whether EU trade charters descended from the 1215 Magna Carta rather than later royal decrees."
    )
    kws = extract_keywords(claim)
    assert "UK" in kws
    assert "US" in kws
    assert "EU" in kws
    query = _build_provider_search_query(claim, force_distill=True)
    for year in ("1763", "1815", "1215"):
        assert year in query
    assert canonicalize_url("https://en.wikipedia.org/wiki/Roe_v._Wade%27s_legacy") == canonicalize_url(
        "https://en.wikipedia.org/wiki/Roe_v._Wade's_legacy"
    )


def test_source_tier_classification_and_authoritative_ranking() -> None:
    """Primary official, institutional, and peer-reviewed sources rank ahead of UGC/video when prefer_authoritative=True."""
    from app.services.search_service import classify_source_tier

    assert classify_source_tier("sci.gov.in") == (5, "primary_official")
    assert classify_source_tier("supremecourt.gov") == (5, "primary_official")
    assert classify_source_tier("archives.gov") == (4, "recognised_institution")
    assert classify_source_tier("nature.com") == (3, "peer_reviewed_academic")
    assert classify_source_tier("britannica.com") == (2, "authoritative_secondary")
    assert classify_source_tier("randomhistoryblog.org") == (1, "general_web")
    assert classify_source_tier("youtube.com") == (0, "low_confidence")
    assert classify_source_tier("study.com") == (0, "low_confidence")

    raw_items = [
        {
            "title": "History Explained Video",
            "url": "https://www.youtube.com/watch?v=12345",
            "snippet": "Video summary covering historical treaties and constitutional debates.",
        },
        {
            "title": "Homework Flashcard Overview",
            "url": "https://study.com/academy/lesson/example.html",
            "snippet": "Student summary card discussing major legal and historical developments.",
        },
        {
            "title": "Encyclopedic Historical Entry",
            "url": "https://www.britannica.com/event/example-history",
            "snippet": "Peer-reviewed reference overview with primary treaty dates and context.",
        },
        {
            "title": "National Archives Primary Record",
            "url": "https://www.archives.gov/founding-docs/example",
            "snippet": "Official primary historical transcript maintained by the National Archives.",
        },
    ]

    ranked = normalize_and_deduplicate(raw_items, limit=4, prefer_authoritative=True)
    publishers = [item.publisher for item in ranked]
    assert publishers == ["archives.gov", "britannica.com", "youtube.com", "study.com"]
    assert ranked[0].source_tier == "recognised_institution"
    assert ranked[-1].source_tier == "low_confidence"


def test_two_letter_uppercase_stopwords_filtered() -> None:
    """Two-letter uppercase stopwords (IN/OF/TO) are dropped while meaningful acronyms (US/UK/EV) remain."""
    from app.services.search_service import extract_keywords

    kws = extract_keywords("IN THE US OF A AND UK POLICY FOR EV GROWTH")
    assert "US" in kws
    assert "UK" in kws
    assert "EV" in kws
    assert "IN" not in kws
    assert "OF" not in kws
