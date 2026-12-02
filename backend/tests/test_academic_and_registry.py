"""Tests for priority India/US/academic source registry and zero-key academic API clients."""

import json
import httpx

from app.core.config import Settings
from app.services.academic_service import (
    retrieve_academic_sources,
    search_crossref_works,
    search_europe_pmc,
    search_openalex_works,
)
from app.services.search_service import normalize_and_deduplicate, search_claim
from app.services.source_registry import (
    classify_source_context,
    detect_research_context,
)


def test_source_registry_india_us_preprint_and_retraction_distinction() -> None:
    """Registry separates official records, press releases, peer-reviewed papers, preprints, and retractions."""
    sci = classify_source_context(
        "sci.gov.in",
        url="https://www.sci.gov.in/judgment/2024-example",
        title="Supreme Court of India Judgment on Constitutional Bench",
    )
    assert sci.tier_rank == 5
    assert sci.tier_label == "primary_official"
    assert sci.document_type == "official_record_or_data"
    assert sci.jurisdiction == "india"

    jk_ceo = classify_source_context("ceojk.nic.in")
    assert jk_ceo.tier_rank == 5
    assert jk_ceo.jurisdiction == "india"

    pib = classify_source_context(
        "pib.gov.in",
        url="https://pib.gov.in/PressReleasePage.aspx?PRID=12345",
        title="Press Release: Cabinet approves scheme",
    )
    assert pib.document_type == "official_announcement"
    assert pib.tier_rank == 4

    preprint = classify_source_context("arxiv.org", document_type="preprint")
    assert preprint.tier_rank == 2
    assert preprint.document_type == "preprint_not_peer_reviewed"

    retracted = classify_source_context("nature.com", document_type="retracted")
    assert retracted.tier_rank == 0
    assert retracted.tier_label == "low_confidence"
    assert retracted.document_type == "retracted_or_flagged"


def test_india_legal_question_prioritizes_indian_primary_sources_over_foreign_or_blogs() -> None:
    """India-focused claims boost Indian statutory/judicial domains ahead of US/general sites."""
    claim = "Did the Supreme Court of India uphold the abrogation of Article 370 in Jammu and Kashmir under the Constitution of India?"
    ctx = detect_research_context(claim)
    assert "india" in ctx.jurisdictions
    assert "legal" in ctx.subjects
    assert "sci.gov.in" in ctx.preferred_domains
    assert "indiacode.nic.in" in ctx.preferred_domains

    raw = [
        {
            "title": "US Supreme Court Overview",
            "url": "https://www.supremecourt.gov/opinions/example",
            "snippet": "Unrelated United States constitutional decision summary.",
        },
        {
            "title": "General Opinion Blog",
            "url": "https://somecommentaryblog.example.com/article-370",
            "snippet": "Editorial commentary discussing constitutional changes in Jammu and Kashmir.",
        },
        {
            "title": "Supreme Court of India Judgment",
            "url": "https://www.sci.gov.in/judgments/article-370-bench",
            "snippet": "Constitution Bench upheld the presidential order under Article 370 regarding Jammu and Kashmir.",
        },
    ]
    ranked = normalize_and_deduplicate(
        raw, limit=3, prefer_authoritative=True, research_context=ctx
    )
    assert ranked[0].publisher == "sci.gov.in"
    assert ranked[0].jurisdiction == "india"


def test_openalex_abstract_reconstruction_and_crossref_fallback() -> None:
    """TEST MOCK: OpenAlex inverted index reconstructs cleanly; failure falls back to Crossref."""

    def openalex_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.openalex.org"
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "id": "https://openalex.org/W12345",
                        "doi": "https://doi.org/10.1038/s41586-024-00001-1",
                        "title": "Lifecycle battery electric vehicle emissions across grids",
                        "publication_date": "2024-06-15",
                        "type": "article",
                        "is_retracted": False,
                        "cited_by_count": 42,
                        "primary_location": {
                            "landing_page_url": "https://www.nature.com/articles/s41586-024-00001-1",
                            "source": {"display_name": "Nature"},
                        },
                        "abstract_inverted_index": {
                            "Lifecycle": [0],
                            "emissions": [1, 4],
                            "depend": [2],
                            "on": [3],
                            "grids.": [5],
                        },
                    }
                ]
            },
        )

    oa_items = search_openalex_works(
        "EV lifecycle emissions grid",
        transport=httpx.MockTransport(openalex_handler),
    )
    assert len(oa_items) == 1
    assert "Lifecycle emissions depend on emissions grids." in oa_items[0]["snippet"]
    assert oa_items[0]["document_type"] == "peer_reviewed_journal"

    called_hosts: list[str] = []

    def fallback_handler(request: httpx.Request) -> httpx.Response:
        called_hosts.append(request.url.host)
        if request.url.host == "api.openalex.org":
            return httpx.Response(503, json={"error": "down"})
        if request.url.host == "api.crossref.org":
            return httpx.Response(
                200,
                json={
                    "message": {
                        "items": [
                            {
                                "DOI": "10.1016/j.energy.2024.100001",
                                "title": ["Comparative grid lifecycle study"],
                                "container-title": ["Energy"],
                                "type": "journal-article",
                                "abstract": "<jats:p>Peer-reviewed lifecycle comparison across national grids.</jats:p>",
                                "published": {"date-parts": [[2024, 5, 1]]},
                                "URL": "https://doi.org/10.1016/j.energy.2024.100001",
                            }
                        ]
                    }
                },
            )
        if request.url.host == "www.ebi.ac.uk":
            return httpx.Response(
                200,
                json={
                    "resultList": {
                        "result": [
                            {
                                "title": "Systematic review of clinical vaccine efficacy",
                                "pmid": "38000001",
                                "doi": "10.1016/S0140-6736(24)00001-0",
                                "journalTitle": "The Lancet",
                                "pubType": "Systematic Review",
                                "pubYear": "2024",
                                "abstractText": "Pooled randomized clinical trial analysis.",
                            }
                        ]
                    }
                },
            )
        raise AssertionError(f"Unexpected host: {request.url.host}")

    combined = retrieve_academic_sources(
        "clinical vaccine efficacy randomized study",
        include_biomedical=True,
        transport=httpx.MockTransport(fallback_handler),
    )
    assert called_hosts == ["api.openalex.org", "api.crossref.org", "www.ebi.ac.uk"]
    assert len(combined) == 2
    assert combined[0]["document_type"] == "peer_reviewed_journal"
    assert combined[1]["document_type"] == "systematic_review"


def test_search_claim_runs_jurisdiction_boost_and_openalex_when_enabled() -> None:
    """TEST MOCK: Hybrid retrieval runs Tavily open search, India domain boost, and OpenAlex together."""
    seen_calls: list[tuple[str, dict | None]] = []

    def hybrid_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.tavily.com":
            body = json.loads(request.content.decode("utf-8"))
            seen_calls.append(("tavily", body))
            if body.get("include_domains"):
                return httpx.Response(
                    200,
                    json={
                        "results": [
                            {
                                "title": "ICMR Longitudinal Diabetes Study Report",
                                "url": "https://www.icmr.org.in/reports/diabetes-2023",
                                "content": "Official Indian Council of Medical Research epidemiological survey across states.",
                                "published_date": "2023-06-09",
                            }
                        ]
                    },
                )
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "title": "YouTube Health Video",
                            "url": "https://www.youtube.com/watch?v=99999",
                            "content": "Unverified social video discussing nutrition and diabetes prevalence in India.",
                        }
                    ]
                },
            )
        if request.url.host == "api.openalex.org":
            seen_calls.append(("openalex", None))
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": "https://openalex.org/W999",
                            "doi": "https://doi.org/10.1016/S2213-8587(23)00119-5",
                            "title": "Metabolic non-communicable disease health report of India",
                            "publication_date": "2023-06-07",
                            "type": "article",
                            "is_retracted": False,
                            "cited_by_count": 210,
                            "primary_location": {
                                "landing_page_url": "https://www.thelancet.com/journals/landia/article/example",
                                "source": {"display_name": "The Lancet Diabetes & Endocrinology"},
                            },
                            "abstract_inverted_index": {
                                "National": [0],
                                "cross-sectional": [1],
                                "survey": [2],
                                "across": [3],
                                "India.": [4],
                            },
                        }
                    ]
                },
            )
        if request.url.host == "www.ebi.ac.uk":
            seen_calls.append(("europepmc", None))
            return httpx.Response(200, json={"resultList": {"result": []}})
        raise AssertionError(f"Unexpected host: {request.url.host}")

    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    provider, results = search_claim(
        "According to an ICMR clinical study in India, diabetes prevalence exceeded 10 percent.",
        settings=settings,
        transport=httpx.MockTransport(hybrid_handler),
        allow_specialist_apis=True,
    )
    assert provider == "tavily"
    hosts_hit = [item[0] for item in seen_calls]
    assert "tavily" in hosts_hit
    assert "openalex" in hosts_hit
    assert "europepmc" in hosts_hit
    assert results[0].publisher in {"icmr.org.in", "thelancet.com"}
    assert results[-1].publisher == "youtube.com"
    assert results[-1].source_tier == "low_confidence"


def test_france_china_uk_think_tanks_and_news_agencies_classification() -> None:
    """Registry classifies France, China, UK official sites, top universities, think tanks, and wire agencies."""
    assert classify_source_context("legifrance.gouv.fr").tier_rank == 5
    assert classify_source_context("legifrance.gouv.fr").jurisdiction == "france"
    assert classify_source_context("stats.gov.cn").tier_rank == 5
    assert classify_source_context("stats.gov.cn").jurisdiction == "china"
    assert classify_source_context("legislation.gov.uk").tier_rank == 5
    assert classify_source_context("legislation.gov.uk").jurisdiction == "uk"

    assert classify_source_context("orfonline.org").tier_label == "recognised_institution"
    assert classify_source_context("brookings.edu").tier_label == "recognised_institution"
    assert classify_source_context("chathamhouse.org").tier_label == "recognised_institution"
    assert classify_source_context("sciencespo.fr").tier_label == "recognised_institution"
    assert classify_source_context("tsinghua.edu.cn").tier_label == "recognised_institution"

    # Public broadcasters and wire agencies stay authoritative_secondary below primary courts
    assert classify_source_context("ddnews.gov.in").tier_label == "authoritative_secondary"
    assert classify_source_context("reuters.com").tier_label == "authoritative_secondary"
    assert classify_source_context("afp.com").tier_label == "authoritative_secondary"
    assert classify_source_context("lemonde.fr").tier_label == "authoritative_secondary"

    fr_ctx = detect_research_context("What did France's INSEE report on inflation?")
    assert "france" in fr_ctx.jurisdictions
    assert "insee.fr" in fr_ctx.preferred_domains

    cn_ctx = detect_research_context("China National People's Congress GDP data")
    assert "china" in cn_ctx.jurisdictions
    assert "stats.gov.cn" in cn_ctx.preferred_domains


def test_india_states_jk_un_and_major_foreign_official_registry() -> None:
    """Registry recognizes India's state/UT portals, J&K bodies, UN/ICJ/ICC/INTERPOL, and major foreign govs."""
    for domain, expected_jurisdiction in [
        ("uidai.gov.in", "india"),
        ("maharashtra.gov.in", "india"),
        ("hckerala.gov.in", "india"),
        ("ceodelhi.gov.in", "india"),
        ("neva.gov.in", "india"),
        ("jkpsc.nic.in", "india"),
        ("jklegislativeassembly.nic.in", "india"),
        ("digitallibrary.un.org", "international"),
        ("treaties.un.org", "international"),
        ("icc-cpi.int", "international"),
        ("interpol.int", "international"),
        ("fatf-gafi.org", "international"),
        ("bundesregierung.de", "international"),
        ("japan.go.jp", "international"),
        ("government.ru", "international"),
        ("canada.ca", "international"),
        ("australia.gov.au", "international"),
    ]:
        classified = classify_source_context(domain)
        assert classified.tier_rank == 5, domain
        assert classified.tier_label == "primary_official", domain
        assert classified.jurisdiction == expected_jurisdiction, domain

    jk_ctx = detect_research_context(
        "Check Jammu and Kashmir Public Service Commission recruitment order",
        jurisdiction_focus="jk",
        source_mode="primary_only",
    )
    assert "jk" in jk_ctx.jurisdictions
    assert "jkpsc.nic.in" in jk_ctx.preferred_domains
    assert "ceojk.nic.in" in jk_ctx.preferred_domains

    states_ctx = detect_research_context(
        "Maharashtra state legislative assembly resolution",
    )
    assert "india_states" in states_ctx.jurisdictions
    assert "maharashtra.gov.in" in states_ctx.preferred_domains
    assert "neva.gov.in" in states_ctx.preferred_domains

    un_ctx = detect_research_context(
        "Security Council resolution status",
        jurisdiction_focus="un_intl",
    )
    assert "un.org" in un_ctx.preferred_domains
    assert "icj-cij.org" in un_ctx.preferred_domains


def test_search_claim_respects_primary_only_comprehensive_and_days_filters() -> None:
    """TEST MOCK: primary_only, comprehensive depth, and days window forward cleanly to Tavily."""
    captured_bodies: list[dict] = []

    def filtered_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.tavily.com":
            body = json.loads(request.content.decode("utf-8"))
            captured_bodies.append(body)
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "title": "General Opinion Commentary",
                            "url": "https://someopinionblog.example.com/jk-policy",
                            "content": "Informal blog commentary about Jammu and Kashmir rules.",
                            "published_date": "2026-01-10",
                        },
                        {
                            "title": "J&K General Administration Department Notification",
                            "url": "https://jkgad.nic.in/notifications/2026-order",
                            "content": "Official notification issued by Jammu and Kashmir General Administration Department.",
                            "published_date": "2026-01-12",
                        },
                    ]
                },
            )
        raise AssertionError(f"Unexpected host: {request.url.host}")

    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    provider, results = search_claim(
        "Did J&K GAD issue a notification in 2026?",
        jurisdiction_focus="jk",
        source_mode="primary_only",
        search_depth="comprehensive",
        days=365,
        settings=settings,
        transport=httpx.MockTransport(filtered_handler),
        allow_specialist_apis=True,
    )
    assert provider == "tavily"
    assert len(captured_bodies) == 1
    assert captured_bodies[0]["days"] == 365
    assert "ceojk.nic.in" in captured_bodies[0]["include_domains"]
    assert captured_bodies[0]["max_results"] >= 12
    assert len(results) == 1
    assert results[0].publisher == "jkgad.nic.in"
    assert results[0].source_tier == "primary_official"


def test_topic_dropdown_dossiers_and_prompt_keyword_auto_detection() -> None:
    """Every topic dropdown option has a frozenset dossier, while unselected prompts auto-detect subjects."""
    from app.schemas.investigation import ALLOWED_CATEGORIES
    from app.services.source_registry import CATEGORY_SOURCE_DOSSIERS, SUBJECT_BOOST_DOMAINS

    for cat in ALLOWED_CATEGORIES:
        assert cat in CATEGORY_SOURCE_DOSSIERS
        assert isinstance(CATEGORY_SOURCE_DOSSIERS[cat], frozenset)
        if cat != "Other":
            assert len(CATEGORY_SOURCE_DOSSIERS[cat]) >= 25
            assert len(SUBJECT_BOOST_DOMAINS[cat]) >= 10

    climate_ctx = detect_research_context("Are electric vehicles better for reducing CO2 emissions?")
    assert "climate_energy" in climate_ctx.subjects
    assert "Climate & Energy" in climate_ctx.matched_categories
    assert "ipcc.ch" in climate_ctx.preferred_domains
    assert "iea.org" in climate_ctx.preferred_domains

    ai_ctx = detect_research_context("How accurate are large language models on cybersecurity benchmarks?")
    assert "technology_ai" in ai_ctx.subjects
    assert "Technology & AI" in ai_ctx.matched_categories
    assert "nist.gov" in ai_ctx.preferred_domains
    assert "ieee.org" in ai_ctx.preferred_domains

    society_ctx = detect_research_context("Does remote work improve employee productivity across workplaces?")
    assert "society_culture" in society_ctx.subjects
    assert "Society & Culture" in society_ctx.matched_categories
    assert "ilo.org" in society_ctx.preferred_domains


def test_search_claim_uses_category_dossier_and_still_serves_unlisted_topics() -> None:
    """TEST MOCK: Selected category boosts subject domains while open-web search still handles brand-new topics."""
    seen_domain_batches: list[list[str] | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.tavily.com":
            body = json.loads(request.content.decode("utf-8"))
            seen_domain_batches.append(body.get("include_domains"))
            if body.get("include_domains"):
                return httpx.Response(200, json={"results": []})
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "title": "Emerging Local Festival Attendance Record 2026",
                            "url": "https://emerging-local-news.example.org/festival-report",
                            "content": "Independent report documenting attendance figures for a newly launched regional event.",
                            "published_date": "2026-04-02",
                        }
                    ]
                },
            )
        if request.url.host == "api.openalex.org":
            return httpx.Response(200, json={"results": []})
        if request.url.host == "api.crossref.org":
            return httpx.Response(200, json={"message": {"items": []}})
        raise AssertionError(f"Unexpected host: {request.url.host}")

    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    provider, results = search_claim(
        "Did the newly launched regional festival draw 50,000 visitors in 2026?",
        category="Technology & AI",
        settings=settings,
        transport=httpx.MockTransport(handler),
        allow_specialist_apis=True,
    )
    assert provider == "tavily"
    assert None in seen_domain_batches
    assert any(batch and "nist.gov" in batch for batch in seen_domain_batches)
    assert len(results) == 1
    assert results[0].publisher == "emerging-local-news.example.org"
    assert results[0].source_tier == "general_web"


def test_large_source_registry_and_international_tld_failsafe_heuristics() -> None:
    """Expanded dossiers cover global bodies and sovereign/academic TLD failsafes classify unlisted domains."""
    from app.schemas.investigation import ALLOWED_CATEGORIES
    from app.services.source_registry import CATEGORY_SOURCE_DOSSIERS, SUBJECT_BOOST_DOMAINS

    for cat in ALLOWED_CATEGORIES:
        assert cat in CATEGORY_SOURCE_DOSSIERS
        if cat != "Other":
            assert len(CATEGORY_SOURCE_DOSSIERS[cat]) >= 60, cat
            assert len(SUBJECT_BOOST_DOMAINS[cat]) >= 24, cat

    for gov_domain in ("hacienda.gob.mx", "treasury.govt.nz", "parlament.gv.at", "mhlw.go.jp"):
        classified = classify_source_context(gov_domain)
        assert classified.tier_rank == 5, gov_domain
        assert classified.tier_label == "primary_official", gov_domain

    for edu_domain in ("unlisted-institute.edu.au", "regional-college.ac.jp", "tech-university.edu.sg"):
        classified = classify_source_context(edu_domain)
        assert classified.tier_rank == 4, edu_domain
        assert classified.tier_label == "recognised_institution", edu_domain

    ctx = detect_research_context("AI chip export rules", category="Technology & AI")
    assert len(ctx.subject_fallback_domains) >= 6
    assert not (set(ctx.subject_fallback_domains) & set(ctx.preferred_domains[:12]))


def test_primary_only_empty_authoritative_failsafe_rescues_via_open_web_and_academic() -> None:
    """TEST MOCK: When primary_only domain search yields 0 authoritative hits, Failsafe A rescues with open-web & OpenAlex."""
    seen_calls: list[tuple[str, list[str] | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.tavily.com":
            body = json.loads(request.content.decode("utf-8"))
            domains = body.get("include_domains")
            seen_calls.append(("tavily", domains))
            if domains:
                return httpx.Response(200, json={"results": []})
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "title": "National Science Foundation Microgrid Assessment",
                            "url": "https://www.nsf.gov/reports/microgrid-2026",
                            "content": "Official institutional assessment of regional microgrid resilience.",
                        }
                    ]
                },
            )
        if request.url.host == "api.openalex.org":
            seen_calls.append(("openalex", None))
            return httpx.Response(200, json={"results": []})
        if request.url.host == "api.crossref.org":
            return httpx.Response(200, json={"message": {"items": []}})
        raise AssertionError(f"Unexpected host: {request.url.host}")

    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    provider, results = search_claim(
        "Did regional microgrid standards change in 2026?",
        source_mode="primary_only",
        settings=settings,
        transport=httpx.MockTransport(handler),
        allow_specialist_apis=True,
    )
    assert provider == "tavily"
    assert ("tavily", None) in seen_calls
    assert ("openalex", None) in seen_calls
    assert len(results) == 1
    assert results[0].publisher == "nsf.gov"
    assert results[0].source_tier == "recognised_institution"


def test_thin_or_empty_primary_search_triggers_relaxed_keyword_and_academic_failsafes() -> None:
    """TEST MOCK: General-topic 0-hit primary query triggers relaxed-keyword retry and automatic OpenAlex rescue."""
    seen_queries: list[str] = []
    called_hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        called_hosts.append(request.url.host)
        if request.url.host == "api.tavily.com":
            body = json.loads(request.content.decode("utf-8"))
            q = body["query"]
            seen_queries.append(q)
            if not body.get("include_domains") and len(seen_queries) >= 2:
                return httpx.Response(
                    200,
                    json={
                        "results": [
                            {
                                "title": "Historical Maritime Lighthouse Archive",
                                "url": "https://archive.example.org/lighthouses/2025",
                                "content": "Verified archival survey of coastal maritime lighthouse restoration.",
                            }
                        ]
                    },
                )
            return httpx.Response(200, json={"results": []})
        if request.url.host == "api.openalex.org":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": "https://openalex.org/W777",
                            "doi": "https://doi.org/10.1000/maritime-lighthouse-2025",
                            "title": "Architectural conservation of nineteenth century maritime lighthouses",
                            "publication_date": "2025-03-01",
                            "type": "article",
                            "is_retracted": False,
                            "cited_by_count": 8,
                            "primary_location": {
                                "landing_page_url": "https://link.springer.com/article/lighthouse-2025",
                                "source": {"display_name": "Journal of Maritime Heritage"},
                            },
                            "abstract_inverted_index": {
                                "Structural": [0],
                                "restoration": [1],
                                "survey": [2],
                                "complete.": [3],
                            },
                        }
                    ]
                },
            )
        if request.url.host == "api.crossref.org":
            return httpx.Response(200, json={"message": {"items": []}})
        raise AssertionError(f"Unexpected host: {request.url.host}")

    settings = Settings(_env_file=None, search_api_key="tvly-test-mock-key", search_provider="tavily")
    provider, results = search_claim(
        "Were several historic timber maritime lighthouses meticulously restored along the northern peninsula in 2025?",
        category="Other",
        settings=settings,
        transport=httpx.MockTransport(handler),
        allow_specialist_apis=True,
    )
    assert provider == "tavily"
    assert "api.openalex.org" in called_hosts
    assert len(seen_queries) >= 2
    assert len(results) == 2
    assert results[0].publisher == "link.springer.com"
    assert results[0].source_tier == "peer_reviewed_academic"

