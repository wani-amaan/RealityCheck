"""External web search service with 3-tier fallback (Tavily/Brave -> Gemini Grounding -> Wikipedia)."""

from concurrent.futures import ThreadPoolExecutor
import ipaddress
import math
import os
import re
from typing import Any
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlparse, urlunparse
import httpx

from app.core.config import Settings, get_settings
from app.schemas.search import SearchResultItem
from app.services.academic_service import retrieve_academic_sources
from app.services.source_registry import (
    ResearchContext,
    classify_source_context,
    classify_source_tier,
    detect_research_context,
    score_source_relevance,
)

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"
GEMINI_SEARCH_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
WIKIPEDIA_API_URL = "https://en.wikipedia.org/w/api.php"
WIKIPEDIA_USER_AGENT = "RealityCheck/1.0 (evidence-investigation-app)"

SEARCH_PLACEHOLDER_KEYS = {
    "",
    "your_search_api_key",
}
GEMINI_PLACEHOLDER_KEYS = {
    "",
    "your_gemini_api_key",
    "my_gemini_api_key",
    "your_ai_api_key",
}

WIKI_STOPWORDS = {
    "about",
    "according",
    "after",
    "against",
    "also",
    "among",
    "and",
    "are",
    "because",
    "been",
    "before",
    "between",
    "both",
    "but",
    "can",
    "claim",
    "claimed",
    "claims",
    "compared",
    "could",
    "did",
    "does",
    "during",
    "each",
    "for",
    "from",
    "had",
    "has",
    "have",
    "having",
    "how",
    "into",
    "its",
    "more",
    "most",
    "not",
    "other",
    "our",
    "over",
    "said",
    "says",
    "should",
    "since",
    "some",
    "statement",
    "such",
    "than",
    "that",
    "the",
    "their",
    "them",
    "then",
    "there",
    "these",
    "they",
    "this",
    "those",
    "through",
    "true",
    "false",
    "under",
    "very",
    "was",
    "were",
    "what",
    "when",
    "where",
    "which",
    "while",
    "who",
    "why",
    "will",
    "with",
    "would",
}

TRACKING_QUERY_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
    "ref",
}

TWO_LETTER_UPPER_STOPWORDS = frozenset(
    {
        "an",
        "as",
        "at",
        "be",
        "by",
        "do",
        "go",
        "he",
        "if",
        "in",
        "is",
        "it",
        "me",
        "my",
        "no",
        "of",
        "on",
        "or",
        "so",
        "to",
        "up",
        "we",
    }
)

MIN_SNIPPET_LENGTH = 20
MAX_SNIPPET_LENGTH = 900
MAX_PROVIDER_QUERY_LENGTH = 380
DEFAULT_MAX_RESULTS = 7


class SearchConfigurationError(Exception):
    """Raised when the search API key or provider configuration is missing."""


class SearchProviderError(Exception):
    """Raised when the external search provider fails, times out, or returns invalid data."""


def extract_publisher(url: str) -> str:
    """Extract a clean publisher/domain name from an HTTP(S) URL."""
    parsed = urlparse(url)
    host = parsed.netloc.lower().strip()
    if host.startswith("www."):
        host = host[4:]
    return host or "unknown"


def _is_disallowed_host(hostname: str | None) -> bool:
    if not hostname:
        return True
    host = hostname.strip().lower().rstrip(".")
    if host in {"localhost", "localhost.localdomain"} or host.endswith(
        (".local", ".internal", ".localhost")
    ):
        return True
    try:
        ip_obj = ipaddress.ip_address(host)
        return (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
            or ip_obj.is_unspecified
        )
    except ValueError:
        return "." not in host


def canonicalize_url(raw_url: str) -> str | None:
    """Validate a public HTTP(S) URL and produce a canonical form for deduplication."""
    if not raw_url or not isinstance(raw_url, str):
        return None
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None
    if _is_disallowed_host(parsed.hostname):
        return None

    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]

    path = unquote(parsed.path).rstrip("/") or ""
    filtered_query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in TRACKING_QUERY_PARAMS
    ]
    query_str = urlencode(filtered_query)

    return urlunparse((scheme, netloc, path, "", query_str, ""))


def _clean_snippet(text: str | None) -> str:
    if not text or not isinstance(text, str):
        return ""
    collapsed = " ".join(text.strip().split())
    if len(collapsed) > MAX_SNIPPET_LENGTH:
        return collapsed[: MAX_SNIPPET_LENGTH - 3].rstrip() + "..."
    return collapsed


def _clean_published_at(raw_date: Any) -> str | None:
    if not raw_date or not isinstance(raw_date, str):
        return None
    cleaned = raw_date.strip()
    return cleaned[:80] if cleaned else None


def _truncate_search_query(cleaned_query: str, max_chars: int = MAX_PROVIDER_QUERY_LENGTH) -> str:
    """Keep search provider queries compact at a word boundary without dropping core opening terms."""
    if len(cleaned_query) <= max_chars:
        return cleaned_query
    sliced = cleaned_query[:max_chars].rstrip()
    last_space = sliced.rfind(" ")
    if last_space >= max_chars // 2:
        sliced = sliced[:last_space].rstrip()
    return sliced or cleaned_query[:max_chars]


def extract_keywords(
    text: str,
    *,
    max_terms: int | None = None,
    lowercase: bool = False,
    extra_stopwords: frozenset[str] = frozenset(),
) -> list[str]:
    """Extract deduplicated content keywords from a claim or search query."""
    tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", text)
    selected: list[str] = []
    seen_lower: set[str] = set()
    for token in tokens:
        lower = token.lower()
        if lower in WIKI_STOPWORDS or lower in extra_stopwords:
            continue
        if (
            len(token) < 3
            and not token.isdigit()
            and not (len(token) == 2 and token.isupper() and lower not in TWO_LETTER_UPPER_STOPWORDS)
        ):
            continue
        if lower in seen_lower:
            continue
        seen_lower.add(lower)
        selected.append(lower if lowercase else token)
        if max_terms is not None and len(selected) >= max_terms:
            break
    return selected


def _build_wikipedia_query(cleaned_query: str, max_terms: int = 8) -> str:
    """Extract high-signal search keywords for Wikipedia full-text article matching."""
    selected = extract_keywords(cleaned_query, max_terms=max_terms)
    if len(selected) >= 2:
        return " ".join(selected)
    return _truncate_search_query(cleaned_query, max_chars=120)


def _build_provider_search_query(cleaned_query: str, *, force_distill: bool = False) -> str:
    """
    Keep short claims intact, while distilling long multi-sentence claims into
    high-signal keywords + explicit 4-digit years so web search stays targeted.
    """
    if not force_distill and len(cleaned_query) <= 180:
        return _truncate_search_query(cleaned_query)

    filler_stopwords = frozenset(
        {
            "actually",
            "although",
            "consequently",
            "fact",
            "furthermore",
            "generally",
            "however",
            "indeed",
            "instead",
            "largely",
            "meanwhile",
            "merely",
            "moreover",
            "mostly",
            "nevertheless",
            "rather",
            "really",
            "simply",
            "therefore",
            "typically",
            "whereas",
            "whether",
        }
    )
    years = re.findall(r"\b(?:1[0-9]{3}|20[0-9]{2})\b", cleaned_query)
    terms = extract_keywords(
        cleaned_query,
        max_terms=16,
        extra_stopwords=filler_stopwords,
    )
    for yr in years:
        if yr not in terms:
            terms.append(yr)
    distilled = " ".join(terms)
    if len(distilled) >= 12:
        return _truncate_search_query(distilled, max_chars=260)
    return _truncate_search_query(cleaned_query)


def _build_relaxed_keyword_query(cleaned_query: str) -> str:
    """Build a compact 5-6 term core query with years for failsafe recovery when strict queries return sparse hits."""
    years = re.findall(r"\b(?:1[0-9]{3}|20[0-9]{2})\b", cleaned_query)
    terms = extract_keywords(cleaned_query, max_terms=6)
    for yr in years[:2]:
        if yr not in terms:
            terms.append(yr)
    if terms:
        return _truncate_search_query(" ".join(terms), max_chars=160)
    return _truncate_search_query(cleaned_query, max_chars=160)


def _build_multi_claim_queries(cleaned_query: str, *, max_queries: int = 4) -> list[str]:
    """
    Decompose long compound claims into distinct sub-queries covering each assertion group
    so retrieval does not miss late-paragraph factual, geographic, or quantitative claims.
    """
    if len(cleaned_query) <= 180:
        return [_truncate_search_query(cleaned_query)]

    raw_sentences = [
        seg.strip()
        for seg in re.split(r"(?<=[.!?])\s+", cleaned_query)
        if len(seg.strip()) >= 12
    ]
    if len(raw_sentences) <= 1:
        return [_build_provider_search_query(cleaned_query)]

    unique_sentences: list[str] = []
    seen_signatures: set[str] = set()
    for sentence in raw_sentences:
        sig = " ".join(extract_keywords(sentence, max_terms=10, lowercase=True))
        if not sig or sig in seen_signatures:
            continue
        seen_signatures.add(sig)
        unique_sentences.append(sentence)

    if len(unique_sentences) <= 1:
        return [_build_provider_search_query(cleaned_query)]

    if len(unique_sentences) <= max_queries:
        groups = [sentence for sentence in unique_sentences]
    else:
        groups = []
        total = len(unique_sentences)
        for idx in range(max_queries):
            start = (idx * total) // max_queries
            end = ((idx + 1) * total) // max_queries
            chunk = " ".join(unique_sentences[start:end]).strip()
            if chunk:
                groups.append(chunk)

    queries: list[str] = []
    seen_queries: set[str] = set()
    for group in groups:
        distilled = _build_provider_search_query(group, force_distill=True)
        if distilled and distilled not in seen_queries:
            queries.append(distilled)
            seen_queries.add(distilled)

    return queries or [_build_provider_search_query(cleaned_query)]


_DOI_PATTERN = re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)\b", re.IGNORECASE)


def _extract_doi(raw_url: str, title: str, snippet: str) -> str | None:
    """Extract a normalized DOI if present in URL, title, or snippet."""
    for candidate in (raw_url, title, snippet):
        match = _DOI_PATTERN.search(candidate)
        if match:
            return match.group(1).rstrip(".,;)").lower()
    return None


def _normalize_title_key(title: str) -> str:
    """Normalize paper/article titles across mirrors (e.g., Springer vs. PubMed Central)."""
    stripped = title.strip()
    if stripped.lower().startswith(("http://", "https://")):
        return ""
    # Strip trailing publication/site suffixes like " | Springer Nature Link"
    for sep in (" | ", " \u2014 ", " - "):
        if sep in stripped:
            head = stripped.split(sep, 1)[0].strip()
            if len(head) >= 24:
                stripped = head
                break
    normalized = re.sub(r"[^a-z0-9]+", "", stripped.lower())
    return normalized if len(normalized) >= 24 else ""


def _is_valid_key(raw_key: str | None, placeholders: set[str]) -> str:
    cleaned = (raw_key or "").strip()
    if not cleaned or cleaned.lower() in placeholders:
        return ""
    return cleaned


def _resolve_gemini_search_key(settings: Settings, *, allow_env: bool) -> str:
    gemini_key = _is_valid_key(settings.gemini_api_key, GEMINI_PLACEHOLDER_KEYS)
    if gemini_key:
        return gemini_key

    ai_key = _is_valid_key(settings.ai_api_key, GEMINI_PLACEHOLDER_KEYS)
    if ai_key and (
        ai_key.startswith(("AIza", "AQ."))
        or (settings.ai_model or "").strip().lower().startswith(("gemini", "gemma"))
    ):
        return ai_key

    if allow_env:
        env_key = _is_valid_key(os.getenv("GEMINI_API_KEY"), GEMINI_PLACEHOLDER_KEYS)
        if env_key:
            return env_key

    return ""


def normalize_and_deduplicate(
    raw_items: list[dict[str, Any]],
    *,
    limit: int = DEFAULT_MAX_RESULTS,
    max_per_publisher: int | None = None,
    prefer_authoritative: bool = False,
    research_context: ResearchContext | None = None,
) -> list[SearchResultItem]:
    """Filter invalid/empty results, deduplicate by URL/DOI/title, and cap result count."""
    seen_canonical_urls: set[str] = set()
    seen_dois: set[str] = set()
    seen_title_keys: set[str] = set()
    unique_entries: list[tuple[int, int, SearchResultItem]] = []

    for idx, item in enumerate(raw_items):
        if not isinstance(item, dict):
            continue

        raw_url = item.get("url")
        if not raw_url or not isinstance(raw_url, str):
            continue

        canonical = canonicalize_url(raw_url)
        if canonical is None or canonical in seen_canonical_urls:
            continue

        title = " ".join(str(item.get("title") or "").strip().split())
        snippet = _clean_snippet(item.get("snippet"))

        # Ignore empty or trivial snippets and missing titles
        if not title or len(snippet) < MIN_SNIPPET_LENGTH:
            continue

        doi = _extract_doi(raw_url, title, snippet)
        if doi and doi in seen_dois:
            continue

        title_key = _normalize_title_key(title)
        if title_key and title_key in seen_title_keys:
            continue

        seen_canonical_urls.add(canonical)
        if doi:
            seen_dois.add(doi)
        if title_key:
            seen_title_keys.add(title_key)

        publisher = extract_publisher(raw_url)
        explicit_doc_type = (
            str(item.get("document_type")).strip()
            if item.get("document_type")
            else None
        )
        classification = classify_source_context(
            publisher,
            url=raw_url,
            title=title,
            snippet=snippet,
            document_type=explicit_doc_type,
        )
        score = (
            score_source_relevance(classification, research_context, publisher=publisher)
            if research_context is not None
            else classification.tier_rank * 10
        )

        unique_entries.append(
            (
                score,
                -idx,
                SearchResultItem(
                    title=title[:300],
                    url=raw_url.strip()[:1000],
                    publisher=publisher,
                    snippet=snippet,
                    published_at=_clean_published_at(item.get("published_at")),
                    source_tier=classification.tier_label,
                    document_type=classification.document_type,
                    jurisdiction=classification.jurisdiction,
                ),
            )
        )

    if prefer_authoritative and unique_entries:
        # Stable descending sort by authority + jurisdiction/subject fit, preserving original rank on ties
        unique_entries.sort(key=lambda entry: (entry[0], entry[1]), reverse=True)

    unique_items = [entry[2] for entry in unique_entries]

    if not max_per_publisher or max_per_publisher <= 0:
        return unique_items[:limit]

    selected: list[SearchResultItem] = []
    overflow: list[SearchResultItem] = []
    publisher_counts: dict[str, int] = {}

    for item in unique_items:
        count = publisher_counts.get(item.publisher, 0)
        if count < max_per_publisher:
            selected.append(item)
            publisher_counts[item.publisher] = count + 1
            if len(selected) >= limit:
                return selected
        else:
            overflow.append(item)

    for item in overflow:
        selected.append(item)
        if len(selected) >= limit:
            break

    return selected


def _resolve_provider(settings: Settings) -> str:
    configured = (settings.search_provider or "tavily").strip().lower()
    if settings.search_api_key.startswith("BSA") and configured == "tavily":
        return "brave"
    if configured not in {"tavily", "brave"}:
        raise SearchConfigurationError(
            f"Unsupported SEARCH_PROVIDER '{configured}'. Use 'tavily' or 'brave'."
        )
    return configured


def _parse_tavily_payload(data: dict[str, Any]) -> list[dict[str, Any]]:
    raw_results = data.get("results")
    if not isinstance(raw_results, list):
        raise SearchProviderError("Tavily returned an unexpected response structure.")
    parsed: list[dict[str, Any]] = []
    for entry in raw_results:
        if not isinstance(entry, dict):
            continue
        parsed.append(
            {
                "title": entry.get("title"),
                "url": entry.get("url"),
                "snippet": entry.get("content") or entry.get("snippet"),
                "published_at": entry.get("published_date"),
            }
        )
    return parsed


def _parse_brave_payload(data: dict[str, Any]) -> list[dict[str, Any]]:
    web_section = data.get("web") or {}
    raw_results = web_section.get("results")
    if not isinstance(raw_results, list):
        raise SearchProviderError("Brave Search returned an unexpected response structure.")
    parsed: list[dict[str, Any]] = []
    for entry in raw_results:
        if not isinstance(entry, dict):
            continue
        parsed.append(
            {
                "title": entry.get("title"),
                "url": entry.get("url"),
                "snippet": entry.get("description"),
                "published_at": entry.get("page_age") or entry.get("age"),
            }
        )
    return parsed


def _parse_gemini_grounding_payload(data: dict[str, Any]) -> list[dict[str, Any]]:
    candidates = data.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise SearchProviderError("Gemini Search Grounding returned no candidates.")

    candidate = candidates[0] if isinstance(candidates[0], dict) else {}
    parts = (candidate.get("content") or {}).get("parts") or []
    candidate_text = " ".join(
        str(part.get("text") or "").strip()
        for part in parts
        if isinstance(part, dict)
    ).strip()

    grounding_metadata = candidate.get("groundingMetadata") or {}
    chunks = grounding_metadata.get("groundingChunks") or []
    if not isinstance(chunks, list) or not chunks:
        raise SearchProviderError(
            "Gemini Search Grounding did not return grounded web citations."
        )

    supports = grounding_metadata.get("groundingSupports") or []
    chunk_snippets: dict[int, list[str]] = {}
    if isinstance(supports, list):
        for support in supports:
            if not isinstance(support, dict):
                continue
            segment_text = str((support.get("segment") or {}).get("text") or "").strip()
            indices = support.get("groundingChunkIndices") or []
            if not segment_text or not isinstance(indices, list):
                continue
            for idx in indices:
                if isinstance(idx, int):
                    chunk_snippets.setdefault(idx, []).append(segment_text)

    parsed: list[dict[str, Any]] = []
    fallback_excerpt = candidate_text[:450].strip() if candidate_text else ""

    for idx, chunk in enumerate(chunks):
        if not isinstance(chunk, dict):
            continue
        web = chunk.get("web") or {}
        if not isinstance(web, dict):
            continue
        raw_url = str(web.get("uri") or "").strip()
        if not raw_url:
            continue
        title = str(web.get("title") or "").strip() or extract_publisher(raw_url)
        matched_segments = " ".join(chunk_snippets.get(idx, [])).strip()
        if len(matched_segments) >= MIN_SNIPPET_LENGTH:
            snippet = matched_segments
        elif len(fallback_excerpt) >= MIN_SNIPPET_LENGTH:
            snippet = fallback_excerpt
        else:
            snippet = f"Grounded web reference from {title} retrieved via Google Search."

        parsed.append(
            {
                "title": title,
                "url": raw_url,
                "snippet": snippet,
                "published_at": None,
            }
        )

    return parsed


def _parse_wikipedia_payload(data: dict[str, Any]) -> list[dict[str, Any]]:
    query_section = data.get("query")
    if not isinstance(query_section, dict):
        return []
    pages = query_section.get("pages")
    if not isinstance(pages, dict) or not pages:
        return []

    sorted_pages = sorted(
        (page for page in pages.values() if isinstance(page, dict)),
        key=lambda page: int(page.get("index", 9999)),
    )

    parsed: list[dict[str, Any]] = []
    for page in sorted_pages:
        title = str(page.get("title") or "").strip()
        if not title:
            continue
        raw_url = str(page.get("fullurl") or "").strip()
        if not raw_url:
            raw_url = f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"

        extract = str(page.get("extract") or "").strip()
        if len(extract) < MIN_SNIPPET_LENGTH:
            continue

        touched = page.get("touched")
        published_at = str(touched)[:10] if isinstance(touched, str) and len(touched) >= 10 else None
        parsed.append(
            {
                "title": f"{title} — Wikipedia",
                "url": raw_url,
                "snippet": extract,
                "published_at": published_at,
            }
        )
    return parsed


def _fetch_single_primary_query(
    provider_query: str,
    *,
    api_key: str,
    provider: str,
    fetch_count: int,
    timeout: httpx.Timeout,
    include_domains: list[str] | None = None,
    tavily_search_depth: str = "advanced",
    days: int | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, Any]]:
    try:
        with httpx.Client(timeout=timeout, transport=transport) as client:
            if provider == "tavily":
                body: dict[str, Any] = {
                    "api_key": api_key,
                    "query": provider_query,
                    "search_depth": tavily_search_depth,
                    "max_results": fetch_count,
                    "include_answer": False,
                    "include_raw_content": False,
                }
                if include_domains:
                    body["include_domains"] = include_domains[:12]
                if days is not None:
                    body["days"] = days
                response = client.post(
                    TAVILY_SEARCH_URL,
                    json=body,
                )
            else:
                response = client.get(
                    BRAVE_SEARCH_URL,
                    params={"q": provider_query, "count": fetch_count},
                    headers={
                        "Accept": "application/json",
                        "X-Subscription-Token": api_key,
                    },
                )
    except httpx.TimeoutException as exc:
        raise SearchProviderError(
            "The external search request timed out. Please try again."
        ) from exc
    except httpx.RequestError as exc:
        raise SearchProviderError(
            "Network error while contacting the external search provider."
        ) from exc

    if response.status_code in {401, 403}:
        raise SearchProviderError(
            "External search provider rejected the configured API key."
        )
    if response.status_code in {402, 429}:
        raise SearchProviderError(
            "External search quota or rate limit exceeded."
        )
    if response.status_code >= 400:
        raise SearchProviderError(
            f"External search provider returned HTTP {response.status_code}."
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise SearchProviderError(
            "External search provider returned invalid JSON."
        ) from exc

    return (
        _parse_tavily_payload(payload)
        if provider == "tavily"
        else _parse_brave_payload(payload)
    )


def _interleave_query_results(batches: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Round-robin merge across sub-query batches so every sub-claim receives balanced slots."""
    merged: list[dict[str, Any]] = []
    max_len = max((len(batch) for batch in batches), default=0)
    for idx in range(max_len):
        for batch in batches:
            if idx < len(batch):
                merged.append(batch[idx])
    return merged


def _search_primary_provider(
    provider_queries: list[str],
    *,
    academic_query: str,
    fetch_count: int,
    clamped_limit: int,
    active_settings: Settings,
    research_context: ResearchContext,
    run_specialist_apis: bool,
    source_mode: str = "multi_source",
    search_depth: str = "standard",
    days: int | None = None,
    transport: httpx.BaseTransport | None = None,
) -> tuple[str, list[SearchResultItem]]:
    api_key = _is_valid_key(active_settings.search_api_key, SEARCH_PLACEHOLDER_KEYS)
    if not api_key:
        raise SearchConfigurationError(
            "SEARCH_API_KEY is not configured. Set a valid search API key in backend/.env."
        )

    provider = _resolve_provider(active_settings)
    timeout = httpx.Timeout(active_settings.search_timeout_seconds)

    primary_only = source_mode == "primary_only"
    run_jurisdiction_call = (
        run_specialist_apis
        and active_settings.enable_jurisdiction_boost
        and provider == "tavily"
        and bool(research_context.preferred_domains)
        and not primary_only
    )
    run_academic_call = (
        run_specialist_apis
        and active_settings.enable_academic_apis
        and not primary_only
        and (research_context.use_academic_apis or search_depth == "comprehensive")
    )

    if (
        len(provider_queries) == 1
        and not run_specialist_apis
        and not run_jurisdiction_call
        and not run_academic_call
        and not primary_only
        and days is None
    ):
        raw_items = _fetch_single_primary_query(
            provider_queries[0],
            api_key=api_key,
            provider=provider,
            fetch_count=fetch_count,
            timeout=timeout,
            transport=transport,
        )
        results = normalize_and_deduplicate(
            raw_items,
            limit=clamped_limit,
            max_per_publisher=2,
            prefer_authoritative=True,
            research_context=research_context,
        )
        if results:
            return provider, results
        relaxed = _build_relaxed_keyword_query(academic_query)
        if relaxed and relaxed != provider_queries[0]:
            try:
                retry_items = _fetch_single_primary_query(
                    relaxed,
                    api_key=api_key,
                    provider=provider,
                    fetch_count=fetch_count,
                    timeout=timeout,
                    transport=transport,
                )
                results = normalize_and_deduplicate(
                    retry_items,
                    limit=clamped_limit,
                    max_per_publisher=2,
                    prefer_authoritative=True,
                    research_context=research_context,
                )
            except SearchProviderError:
                pass
        return provider, results

    per_query_count = (
        fetch_count
        if len(provider_queries) == 1
        else max(5, min(8, math.ceil(fetch_count / len(provider_queries)) + 3))
    )
    batches: list[list[dict[str, Any]]] = []
    errors: list[SearchProviderError] = []

    academic_timeout = httpx.Timeout(min(active_settings.search_timeout_seconds, 5.5), connect=3.5)
    base_domains = (
        research_context.preferred_domains
        if primary_only and provider == "tavily" and research_context.preferred_domains
        else None
    )
    tasks: list[tuple[str, list[str] | None]] = [(q, base_domains) for q in provider_queries]
    if run_jurisdiction_call:
        primary_boost = research_context.preferred_domains[:12]
        tasks.append((academic_query, primary_boost))
        extra_subject_domains = [
            domain
            for domain in research_context.subject_preferred_domains
            if domain not in primary_boost
        ]
        if extra_subject_domains:
            tasks.append((academic_query, list(research_context.subject_preferred_domains[:12])))

    if transport is None:
        max_workers = len(tasks) + (1 if run_academic_call else 0)
        with ThreadPoolExecutor(max_workers=max(1, max_workers)) as executor:
            primary_futures = [
                executor.submit(
                    _fetch_single_primary_query,
                    q,
                    api_key=api_key,
                    provider=provider,
                    fetch_count=5 if (domains and not primary_only) else per_query_count,
                    timeout=timeout,
                    include_domains=domains,
                    days=days,
                    transport=None,
                )
                for q, domains in tasks
            ]
            academic_future = (
                executor.submit(
                    retrieve_academic_sources,
                    academic_query,
                    include_biomedical=research_context.use_biomedical_api,
                    max_results=5 if search_depth == "comprehensive" else 4,
                    timeout=academic_timeout,
                    transport=None,
                )
                if run_academic_call
                else None
            )

            for fut in primary_futures:
                try:
                    batches.append(fut.result())
                except SearchProviderError as exc:
                    errors.append(exc)

            if academic_future is not None:
                try:
                    acad_items = academic_future.result()
                    if acad_items:
                        batches.append(acad_items)
                except Exception:
                    pass
    else:
        for q, domains in tasks:
            try:
                batches.append(
                    _fetch_single_primary_query(
                        q,
                        api_key=api_key,
                        provider=provider,
                        fetch_count=5 if (domains and not primary_only) else per_query_count,
                        timeout=timeout,
                        include_domains=domains,
                        days=days,
                        transport=transport,
                    )
                )
            except SearchProviderError as exc:
                errors.append(exc)
        if run_academic_call:
            try:
                acad_items = retrieve_academic_sources(
                    academic_query,
                    include_biomedical=research_context.use_biomedical_api,
                    max_results=5 if search_depth == "comprehensive" else 4,
                    timeout=academic_timeout,
                    transport=transport,
                )
                if acad_items:
                    batches.append(acad_items)
            except Exception:
                pass

    if not batches and errors:
        raise errors[0]

    merged_raw = _interleave_query_results(batches)
    results = normalize_and_deduplicate(
        merged_raw,
        limit=clamped_limit,
        max_per_publisher=2,
        prefer_authoritative=True,
        research_context=research_context,
    )

    def _run_extra_primary_calls(
        extra_tasks: list[tuple[str, list[str] | None]],
        *,
        include_academic_rescue: bool,
    ) -> bool:
        added = False
        for eq, edomains in extra_tasks:
            try:
                extra_batch = _fetch_single_primary_query(
                    eq,
                    api_key=api_key,
                    provider=provider,
                    fetch_count=5 if edomains else per_query_count,
                    timeout=timeout,
                    include_domains=edomains,
                    days=days,
                    transport=transport,
                )
                if extra_batch:
                    batches.append(extra_batch)
                    added = True
            except SearchProviderError:
                pass
        if include_academic_rescue:
            try:
                acad_rescue = retrieve_academic_sources(
                    academic_query,
                    include_biomedical=research_context.use_biomedical_api,
                    max_results=5 if search_depth == "comprehensive" else 4,
                    timeout=academic_timeout,
                    transport=transport,
                )
                if acad_rescue:
                    batches.append(acad_rescue)
                    added = True
            except Exception:
                pass
        return added

    if primary_only:
        authoritative_only = [
            item
            for item in results
            if item.source_tier in {"primary_official", "recognised_institution", "peer_reviewed_academic"}
        ]
        if authoritative_only:
            return provider, authoritative_only

        # Failsafe A: If domain-scoped primary_only search returned 0 authoritative sources,
        # rescue via unrestricted open-web search + wave-2 fallback domains + academic APIs.
        rescue_tasks: list[tuple[str, list[str] | None]] = [(academic_query, None)]
        if provider == "tavily" and research_context.subject_fallback_domains:
            rescue_tasks.append((academic_query, list(research_context.subject_fallback_domains[:12])))
        if _run_extra_primary_calls(
            rescue_tasks,
            include_academic_rescue=(
                run_specialist_apis
                and active_settings.enable_academic_apis
                and not run_academic_call
            ),
        ):
            results = normalize_and_deduplicate(
                _interleave_query_results(batches),
                limit=clamped_limit,
                max_per_publisher=2,
                prefer_authoritative=True,
                research_context=research_context,
            )
            authoritative_rescued = [
                item
                for item in results
                if item.source_tier in {"primary_official", "recognised_institution", "peer_reviewed_academic"}
            ]
            if authoritative_rescued:
                return provider, authoritative_rescued
        return provider, results

    # Failsafe B: When wave-1 curated domains & primary queries return 0 or thin (<3) results,
    # expand via wave-2 fallback domains, relaxed broad-keyword open search, and academic APIs.
    need_relaxed_retry = len(results) == 0
    need_wave2_domains = (
        run_specialist_apis
        and provider == "tavily"
        and bool(research_context.subject_fallback_domains)
        and (len(results) < min(3, clamped_limit))
        and (run_jurisdiction_call or need_relaxed_retry)
    )
    need_academic_rescue = (
        run_specialist_apis
        and active_settings.enable_academic_apis
        and not run_academic_call
        and (
            len(results) < min(3, clamped_limit)
            or not any(
                item.source_tier in {"primary_official", "recognised_institution", "peer_reviewed_academic"}
                for item in results
            )
        )
    )

    if need_relaxed_retry or need_wave2_domains or need_academic_rescue:
        failsafe_tasks: list[tuple[str, list[str] | None]] = []
        if need_wave2_domains:
            failsafe_tasks.append((academic_query, list(research_context.subject_fallback_domains[:12])))
        if need_relaxed_retry:
            relaxed = _build_relaxed_keyword_query(academic_query)
            if relaxed and relaxed not in provider_queries:
                failsafe_tasks.append((relaxed, None))
        if _run_extra_primary_calls(
            failsafe_tasks,
            include_academic_rescue=need_academic_rescue,
        ):
            results = normalize_and_deduplicate(
                _interleave_query_results(batches),
                limit=clamped_limit,
                max_per_publisher=2,
                prefer_authoritative=True,
                research_context=research_context,
            )

    return provider, results


def _search_with_gemini_grounding(
    provider_query: str,
    *,
    gemini_key: str,
    clamped_limit: int,
    active_settings: Settings,
    research_context: ResearchContext | None = None,
    transport: httpx.BaseTransport | None = None,
) -> tuple[str, list[SearchResultItem]]:
    configured_model = (active_settings.gemini_search_model or "gemini-flash-lite-latest").strip()
    if not configured_model.lower().startswith("gemini"):
        configured_model = "gemini-flash-lite-latest"

    timeout = httpx.Timeout(max(active_settings.search_timeout_seconds, 25.0))
    endpoint = f"{GEMINI_SEARCH_BASE_URL}/{configured_model}:generateContent"

    try:
        with httpx.Client(timeout=timeout, transport=transport) as client:
            response = client.post(
                endpoint,
                params={"key": gemini_key},
                json={
                    "contents": [
                        {
                            "role": "user",
                            "parts": [
                                {
                                    "text": (
                                        "Search the web for reliable, factual sources to evaluate "
                                        "this claim. Summarize the key findings from retrieved web "
                                        "sources concisely in plain text:\n\n"
                                        f"{provider_query}"
                                    )
                                }
                            ],
                        }
                    ],
                    "tools": [{"googleSearch": {}}],
                },
            )
    except httpx.TimeoutException as exc:
        raise SearchProviderError(
            "Gemini Search Grounding request timed out."
        ) from exc
    except httpx.RequestError as exc:
        raise SearchProviderError(
            "Network error while contacting Gemini Search Grounding."
        ) from exc

    if response.status_code in {401, 403}:
        raise SearchProviderError("Gemini API rejected the configured key during search.")
    if response.status_code in {402, 429}:
        raise SearchProviderError("Gemini API quota or rate limit exceeded during search.")
    if response.status_code >= 400:
        raise SearchProviderError(
            f"Gemini Search Grounding returned HTTP {response.status_code}."
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise SearchProviderError(
            "Gemini Search Grounding returned invalid JSON."
        ) from exc

    raw_items = _parse_gemini_grounding_payload(payload)
    results = normalize_and_deduplicate(
        raw_items,
        limit=clamped_limit,
        prefer_authoritative=research_context is not None,
        research_context=research_context,
    )
    if not results:
        raise SearchProviderError(
            "Gemini Search Grounding returned no usable web source links."
        )
    return "gemini-grounding", results


def search_wikipedia_sources(
    query: str,
    *,
    max_results: int = DEFAULT_MAX_RESULTS,
    settings: Settings | None = None,
    research_context: ResearchContext | None = None,
    transport: httpx.BaseTransport | None = None,
) -> tuple[str, list[SearchResultItem]]:
    """Query public Wikipedia articles over HTTPS with zero API key or LLM token usage."""
    active_settings = settings or get_settings()
    cleaned_query = " ".join(query.strip().split())
    if len(cleaned_query) < 3:
        raise ValueError("Search query must be at least 3 characters long.")

    clamped_limit = max(3, min(8, max_results))
    fetch_count = min(10, clamped_limit + 2)
    timeout = httpx.Timeout(active_settings.search_timeout_seconds)

    primary_wiki_query = _build_wikipedia_query(cleaned_query, max_terms=8)
    candidate_queries = [primary_wiki_query]
    for retry_terms in (3, 2):
        compact_retry_query = _build_wikipedia_query(cleaned_query, max_terms=retry_terms)
        if compact_retry_query and compact_retry_query not in candidate_queries:
            candidate_queries.append(compact_retry_query)

    try:
        with httpx.Client(timeout=timeout, transport=transport) as client:
            for wiki_query in candidate_queries:
                response = client.get(
                    WIKIPEDIA_API_URL,
                    params={
                        "action": "query",
                        "generator": "search",
                        "gsrsearch": wiki_query,
                        "gsrlimit": str(fetch_count),
                        "prop": "extracts|info",
                        "exintro": "1",
                        "explaintext": "1",
                        "exsentences": "4",
                        "inprop": "url",
                        "format": "json",
                        "utf8": "1",
                    },
                    headers={
                        "Accept": "application/json",
                        "User-Agent": WIKIPEDIA_USER_AGENT,
                    },
                )
                if response.status_code >= 400:
                    raise SearchProviderError(
                        f"Wikipedia fallback returned HTTP {response.status_code}."
                    )
                try:
                    payload = response.json()
                except ValueError as exc:
                    raise SearchProviderError(
                        "Wikipedia fallback returned invalid JSON."
                    ) from exc

                raw_items = _parse_wikipedia_payload(payload)
                results = normalize_and_deduplicate(
                    raw_items,
                    limit=clamped_limit,
                    prefer_authoritative=research_context is not None,
                    research_context=research_context,
                )
                if results:
                    return "wikipedia-fallback", results
    except httpx.TimeoutException as exc:
        raise SearchProviderError("Wikipedia fallback request timed out.") from exc
    except httpx.RequestError as exc:
        raise SearchProviderError(
            "Network error while contacting Wikipedia fallback."
        ) from exc

    return "wikipedia-fallback", []


def search_claim(
    query: str,
    *,
    max_results: int = DEFAULT_MAX_RESULTS,
    category: str | None = None,
    jurisdiction_focus: str = "auto",
    source_mode: str = "multi_source",
    search_depth: str = "standard",
    days: int | None = None,
    settings: Settings | None = None,
    transport: httpx.BaseTransport | None = None,
    allow_fallback: bool | None = None,
    allow_specialist_apis: bool | None = None,
) -> tuple[str, list[SearchResultItem]]:
    """
    Search external web sources for a factual claim or query.

    Order of retrieval when fallback is enabled:
      1. Primary configured provider (Tavily or Brave via SEARCH_API_KEY) + jurisdiction/subject/academic enrichment
      2. Gemini Search Grounding (via GEMINI_API_KEY)
      3. Public Wikipedia reference archive (no API key or tokens required)
    """
    active_settings = settings or get_settings()
    cleaned_query = " ".join(query.strip().split())
    if len(cleaned_query) < 3:
        raise ValueError("Search query must be at least 3 characters long.")

    research_context = detect_research_context(
        cleaned_query,
        category=category,
        jurisdiction_focus=jurisdiction_focus,
        source_mode=source_mode,
    )
    provider_query = _build_provider_search_query(cleaned_query)
    academic_query = _build_provider_search_query(cleaned_query, force_distill=True)
    provider_queries = _build_multi_claim_queries(cleaned_query)
    target_limit = max(max_results, 10) if search_depth == "comprehensive" else max_results
    clamped_limit = max(5, min(12, target_limit))
    fetch_count = min(20, clamped_limit + (8 if search_depth == "comprehensive" else 6))
    effective_fallback = (
        active_settings.enable_search_fallback
        if allow_fallback is None
        else allow_fallback
    )
    run_specialist_apis = (
        (transport is None)
        if allow_specialist_apis is None
        else allow_specialist_apis
    )

    errors: list[str] = []
    primary_key = _is_valid_key(active_settings.search_api_key, SEARCH_PLACEHOLDER_KEYS)

    # Tier 1: Primary search provider (Tavily or Brave) + parallel jurisdiction & academic enrichment
    if primary_key:
        try:
            provider, results = _search_primary_provider(
                provider_queries,
                academic_query=academic_query,
                fetch_count=fetch_count,
                clamped_limit=clamped_limit,
                active_settings=active_settings,
                research_context=research_context,
                run_specialist_apis=run_specialist_apis,
                source_mode=source_mode,
                search_depth=search_depth,
                days=days,
                transport=transport,
            )
            if results:
                if (
                    transport is None
                    and effective_fallback
                    and active_settings.enable_wikipedia_fallback
                    and len(results) < min(3, clamped_limit)
                ):
                    try:
                        _wiki_p, wiki_sup = search_wikipedia_sources(
                            cleaned_query,
                            max_results=3,
                            settings=active_settings,
                            research_context=research_context,
                        )
                        if wiki_sup:
                            combined_raw = [
                                {
                                    "title": item.title,
                                    "url": item.url,
                                    "snippet": item.snippet,
                                    "published_at": item.published_at,
                                    "document_type": item.document_type,
                                }
                                for item in [*results, *wiki_sup]
                            ]
                            results = normalize_and_deduplicate(
                                combined_raw,
                                limit=clamped_limit,
                                max_per_publisher=2,
                                prefer_authoritative=True,
                                research_context=research_context,
                            )
                    except SearchProviderError:
                        pass
                return provider, results
            if not effective_fallback:
                return provider, results
            errors.append(f"{provider} returned 0 usable results.")
        except SearchProviderError as exc:
            if not effective_fallback:
                raise
            errors.append(str(exc))
    else:
        if not effective_fallback:
            raise SearchConfigurationError(
                "SEARCH_API_KEY is not configured. Set a valid search API key in backend/.env."
            )
        errors.append("SEARCH_API_KEY is not configured.")

    # Tier 2: Gemini Search Grounding fallback
    gemini_key = _resolve_gemini_search_key(
        active_settings, allow_env=(settings is None)
    )
    if effective_fallback and gemini_key:
        try:
            return _search_with_gemini_grounding(
                provider_query,
                gemini_key=gemini_key,
                clamped_limit=clamped_limit,
                active_settings=active_settings,
                research_context=research_context,
                transport=transport,
            )
        except SearchProviderError as exc:
            errors.append(str(exc))

    # Tier 3: Free public Wikipedia fallback (no tokens or API keys required)
    if effective_fallback and active_settings.enable_wikipedia_fallback:
        try:
            wiki_provider, wiki_results = search_wikipedia_sources(
                cleaned_query,
                max_results=clamped_limit,
                settings=active_settings,
                research_context=research_context,
                transport=transport,
            )
            if wiki_results:
                return wiki_provider, wiki_results
            errors.append("Wikipedia fallback returned 0 matching articles.")
        except SearchProviderError as exc:
            errors.append(str(exc))

    if not primary_key and not gemini_key and not active_settings.enable_wikipedia_fallback:
        raise SearchConfigurationError(
            "SEARCH_API_KEY is not configured. Set a valid search API key in backend/.env."
        )

    raise SearchProviderError(
        "Unable to retrieve web sources across search fallbacks. " + " ".join(errors)
    )

