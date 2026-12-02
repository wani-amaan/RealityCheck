"""Coordinated synchronous claim investigation workflow."""

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.user import User
from app.services.ai_service import (
    AIConfigurationError,
    AIProviderError,
    analyze_claim_evidence,
    build_extractive_fallback_analysis,
)
from app.services.search_service import (
    SearchProviderError,
    SearchResultItem,
    canonicalize_url,
    search_claim,
    search_wikipedia_sources,
)

MAX_SOURCES_FOR_ANALYSIS = 10


class NoSearchResultsError(Exception):
    """Raised when the search API returns zero usable results for a claim."""


def run_investigation(
    db: Session,
    *,
    current_user: User,
    claim: str,
    category: str | None = None,
    jurisdiction_focus: str = "auto",
    source_mode: str = "multi_source",
    search_depth: str = "standard",
    days: int | None = None,
) -> Investigation:
    """
    Execute the complete synchronous investigation pipeline:
    1. Validate claim input
    2. Retrieve and deduplicate external web sources (Tavily/Brave -> Gemini -> Wikipedia)
    3. Analyze retrieved snippets with the AI service (falling back to source-grounded
       extractive synthesis if AI tokens/quota are exhausted or unavailable)
    4. Validate structured AI response and every cited source URL
    5. Persist Investigation and Evidence rows in database
    """
    cleaned_claim = " ".join(claim.strip().split())
    if len(cleaned_claim) < 10:
        raise ValueError("Claim must be at least 10 characters long.")

    active_settings = get_settings()

    # Step 1: Search and deduplicate external sources
    target_results = 12 if search_depth == "comprehensive" else MAX_SOURCES_FOR_ANALYSIS
    search_provider, search_results = search_claim(
        cleaned_claim,
        max_results=target_results,
        category=category,
        jurisdiction_focus=jurisdiction_focus,
        source_mode=source_mode,
        search_depth=search_depth,
        days=days,
    )
    if not search_results:
        raise NoSearchResultsError(
            "No usable external sources were retrieved for this claim. Try rephrasing with specific factual terms."
        )

    bounded_sources: list[SearchResultItem] = list(search_results[:target_results])

    # Step 2: AI evidence analysis + Pydantic schema & citation validation
    try:
        analysis, matched_sources = analyze_claim_evidence(
            cleaned_claim,
            bounded_sources,
        )
    except (AIConfigurationError, AIProviderError) as exc:
        if not active_settings.enable_ai_fallback:
            raise

        if (
            search_provider != "wikipedia-fallback"
            and len(bounded_sources) < 3
            and active_settings.enable_wikipedia_fallback
        ):
            try:
                _wiki_provider, wiki_results = search_wikipedia_sources(
                    cleaned_claim,
                    max_results=MAX_SOURCES_FOR_ANALYSIS - len(bounded_sources),
                )
                seen = {
                    canonicalize_url(src.url) or src.url for src in bounded_sources
                }
                for wiki_item in wiki_results:
                    canon = canonicalize_url(wiki_item.url) or wiki_item.url
                    if canon not in seen:
                        bounded_sources.append(wiki_item)
                        seen.add(canon)
            except SearchProviderError:
                pass

        analysis, matched_sources = build_extractive_fallback_analysis(
            cleaned_claim,
            bounded_sources,
            fallback_reason=str(exc),
            search_provider=search_provider,
        )

    # Step 3: Persist completed Investigation and validated Evidence rows atomically
    investigation = Investigation(
        user_id=current_user.id,
        original_claim=cleaned_claim,
        category=category.strip() if category and category.strip() else None,
        summary=analysis.summary,
        assessment=analysis.assessment.value,
        limitations=analysis.limitations,
        status="completed",
    )
    db.add(investigation)
    db.flush()

    for item in analysis.evidence:
        verified_source = matched_sources[item.source_url]
        evidence_row = Evidence(
            investigation_id=investigation.id,
            title=verified_source.title,
            publisher=verified_source.publisher,
            url=verified_source.url,
            published_at=verified_source.published_at,
            extracted_text=item.extracted_text,
            classification=item.classification.value,
            explanation=item.explanation,
        )
        db.add(evidence_row)

    db.commit()
    db.refresh(investigation)
    return investigation
