"""Zero-key public academic discovery clients (OpenAlex, Crossref, and Europe PMC)."""

from html import unescape
import re
from typing import Any
import httpx

OPENALEX_WORKS_URL = "https://api.openalex.org/works"
CROSSREF_WORKS_URL = "https://api.crossref.org/works"
EUROPE_PMC_SEARCH_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
ACADEMIC_USER_AGENT = "RealityCheck/1.0 (https://github.com/wani-amaan/RealityCheck)"

_JATS_TAG_RE = re.compile(r"<[^>]+>")


def _reconstruct_openalex_abstract(inverted_index: Any) -> str:
    """Reconstruct readable abstract text from OpenAlex abstract_inverted_index."""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return ""
    positioned_words: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int) and pos >= 0:
                positioned_words.append((pos, word))
    if not positioned_words:
        return ""
    positioned_words.sort(key=lambda item: item[0])
    return " ".join(word for _pos, word in positioned_words).strip()


def _strip_jats_tags(raw_abstract: str | None) -> str:
    if not raw_abstract or not isinstance(raw_abstract, str):
        return ""
    cleaned = _JATS_TAG_RE.sub(" ", unescape(raw_abstract))
    return " ".join(cleaned.split()).strip()


def _normalize_doi_url(raw_doi: str | None) -> str:
    if not raw_doi or not isinstance(raw_doi, str):
        return ""
    cleaned = raw_doi.strip()
    if cleaned.startswith(("http://", "https://")):
        return cleaned
    return f"https://doi.org/{cleaned.lstrip('/')}"


def search_openalex_works(
    query: str,
    *,
    max_results: int = 4,
    timeout: httpx.Timeout | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, Any]]:
    """Query OpenAlex free REST API for peer-reviewed works, DOIs, and abstracts."""
    effective_timeout = timeout or httpx.Timeout(5.5, connect=3.5)
    params = {
        "search": query,
        "per-page": str(max(1, min(6, max_results))),
        "select": "id,doi,title,publication_year,publication_date,type,is_retracted,cited_by_count,primary_location,open_access,abstract_inverted_index",
    }
    try:
        with httpx.Client(timeout=effective_timeout, transport=transport) as client:
            resp = client.get(
                OPENALEX_WORKS_URL,
                params=params,
                headers={"Accept": "application/json", "User-Agent": ACADEMIC_USER_AGENT},
            )
    except (httpx.TimeoutException, httpx.RequestError):
        return []

    if resp.status_code >= 400:
        return []

    try:
        payload = resp.json()
    except ValueError:
        return []

    results = payload.get("results")
    if not isinstance(results, list):
        return []

    parsed: list[dict[str, Any]] = []
    for work in results:
        if not isinstance(work, dict):
            continue
        title = " ".join(str(work.get("title") or "").split()).strip()
        if not title:
            continue

        primary_loc = work.get("primary_location") or {}
        source_meta = primary_loc.get("source") or {} if isinstance(primary_loc, dict) else {}
        oa_meta = work.get("open_access") or {}

        landing_url = (
            (primary_loc.get("landing_page_url") if isinstance(primary_loc, dict) else None)
            or (oa_meta.get("oa_url") if isinstance(oa_meta, dict) else None)
            or _normalize_doi_url(work.get("doi"))
            or str(work.get("id") or "")
        )
        if not landing_url or not str(landing_url).startswith(("http://", "https://")):
            continue

        work_type = str(work.get("type") or "").lower()
        is_retracted = bool(work.get("is_retracted"))
        if is_retracted:
            doc_type = "retracted"
        elif work_type == "preprint":
            doc_type = "preprint"
        elif work_type == "review":
            doc_type = "systematic_review"
        else:
            doc_type = "peer_reviewed_journal"

        journal_name = str(source_meta.get("display_name") or "").strip() if isinstance(source_meta, dict) else ""
        cited_by = work.get("cited_by_count")
        abstract = _reconstruct_openalex_abstract(work.get("abstract_inverted_index"))
        meta_prefix_parts: list[str] = []
        if is_retracted:
            meta_prefix_parts.append("[RETRACTED]")
        elif doc_type == "preprint":
            meta_prefix_parts.append("[PREPRINT - NOT PEER-REVIEWED]")
        if journal_name:
            meta_prefix_parts.append(f"Venue: {journal_name}")
        if isinstance(cited_by, int):
            meta_prefix_parts.append(f"Citations: {cited_by}")
        if work.get("doi"):
            meta_prefix_parts.append(f"DOI: {work['doi']}")

        meta_prefix = "; ".join(meta_prefix_parts)
        if abstract:
            snippet = f"{meta_prefix}. {abstract}" if meta_prefix else abstract
        elif meta_prefix:
            snippet = f"{title} ({meta_prefix})."
        else:
            continue

        pub_date = str(work.get("publication_date") or work.get("publication_year") or "").strip() or None
        parsed.append(
            {
                "title": title,
                "url": str(landing_url),
                "snippet": snippet,
                "published_at": pub_date,
                "document_type": doc_type,
            }
        )
    return parsed


def search_crossref_works(
    query: str,
    *,
    max_results: int = 4,
    timeout: httpx.Timeout | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, Any]]:
    """Query Crossref REST API as a zero-key bibliographic metadata and retraction check fallback."""
    effective_timeout = timeout or httpx.Timeout(5.5, connect=3.5)
    params = {
        "query": query,
        "rows": str(max(1, min(5, max_results))),
        "select": "DOI,title,container-title,publisher,type,abstract,published,URL,update-to",
    }
    try:
        with httpx.Client(timeout=effective_timeout, transport=transport) as client:
            resp = client.get(
                CROSSREF_WORKS_URL,
                params=params,
                headers={"Accept": "application/json", "User-Agent": ACADEMIC_USER_AGENT},
            )
    except (httpx.TimeoutException, httpx.RequestError):
        return []

    if resp.status_code >= 400:
        return []

    try:
        payload = resp.json()
    except ValueError:
        return []

    items = ((payload.get("message") or {}).get("items")) if isinstance(payload, dict) else None
    if not isinstance(items, list):
        return []

    parsed: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        titles = item.get("title") or []
        title = " ".join(str(titles[0] if isinstance(titles, list) and titles else "").split()).strip()
        url = str(item.get("URL") or _normalize_doi_url(item.get("DOI"))).strip()
        if not title or not url.startswith(("http://", "https://")):
            continue

        updates = item.get("update-to") or []
        is_retracted = any(
            isinstance(upd, dict) and str(upd.get("type") or "").lower() == "retraction"
            for upd in updates
        )
        work_type = str(item.get("type") or "").lower()
        doc_type = (
            "retracted"
            if is_retracted
            else ("preprint" if "posted-content" in work_type else "peer_reviewed_journal")
        )

        container = item.get("container-title") or []
        journal_name = str(container[0] if isinstance(container, list) and container else "").strip()
        publisher = str(item.get("publisher") or "").strip()
        doi = str(item.get("DOI") or "").strip()
        abstract = _strip_jats_tags(item.get("abstract"))

        meta_parts: list[str] = []
        if is_retracted:
            meta_parts.append("[RETRACTED]")
        elif doc_type == "preprint":
            meta_parts.append("[PREPRINT - NOT PEER-REVIEWED]")
        if journal_name:
            meta_parts.append(f"Journal: {journal_name}")
        elif publisher:
            meta_parts.append(f"Publisher: {publisher}")
        if doi:
            meta_parts.append(f"DOI: {doi}")
        meta_prefix = "; ".join(meta_parts)

        if abstract:
            snippet = f"{meta_prefix}. {abstract}" if meta_prefix else abstract
        elif meta_prefix:
            snippet = f"{title} ({meta_prefix})."
        else:
            continue

        date_parts = ((item.get("published") or {}).get("date-parts") or [[]])[0]
        pub_date = "-".join(str(part).zfill(2) for part in date_parts[:3]) if date_parts else None
        parsed.append(
            {
                "title": title,
                "url": url,
                "snippet": snippet,
                "published_at": pub_date or None,
                "document_type": doc_type,
            }
        )
    return parsed


def search_europe_pmc(
    query: str,
    *,
    max_results: int = 4,
    timeout: httpx.Timeout | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, Any]]:
    """Query Europe PMC (PubMed + peer-reviewed biomedical & clinical abstracts) with zero API key."""
    effective_timeout = timeout or httpx.Timeout(5.5, connect=3.5)
    params = {
        "query": query,
        "format": "json",
        "resultType": "core",
        "pageSize": str(max(1, min(5, max_results))),
    }
    try:
        with httpx.Client(timeout=effective_timeout, transport=transport) as client:
            resp = client.get(
                EUROPE_PMC_SEARCH_URL,
                params=params,
                headers={"Accept": "application/json", "User-Agent": ACADEMIC_USER_AGENT},
            )
    except (httpx.TimeoutException, httpx.RequestError):
        return []

    if resp.status_code >= 400:
        return []

    try:
        payload = resp.json()
    except ValueError:
        return []

    records = ((payload.get("resultList") or {}).get("result")) if isinstance(payload, dict) else None
    if not isinstance(records, list):
        return []

    parsed: list[dict[str, Any]] = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        title = " ".join(str(rec.get("title") or "").split()).strip()
        if not title:
            continue

        pmid = str(rec.get("pmid") or "").strip()
        pmcid = str(rec.get("pmcid") or "").strip()
        doi = str(rec.get("doi") or "").strip()
        if pmcid:
            url = f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/"
        elif pmid:
            url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
        elif doi:
            url = _normalize_doi_url(doi)
        else:
            continue

        pub_type = str(rec.get("pubType") or "").lower()
        source_code = str(rec.get("source") or "").upper()
        if "retracted" in pub_type or rec.get("isRetracted") == "Y":
            doc_type = "retracted"
        elif source_code == "PPR" or "preprint" in pub_type:
            doc_type = "preprint"
        elif "meta-analysis" in pub_type or "systematic review" in pub_type or "review" in pub_type:
            doc_type = "systematic_review"
        else:
            doc_type = "peer_reviewed_journal"

        journal = str(rec.get("journalTitle") or "").strip()
        abstract = _strip_jats_tags(rec.get("abstractText"))
        meta_parts: list[str] = []
        if doc_type == "retracted":
            meta_parts.append("[RETRACTED]")
        elif doc_type == "preprint":
            meta_parts.append("[PREPRINT - NOT PEER-REVIEWED]")
        elif doc_type == "systematic_review":
            meta_parts.append("[REVIEW / META-ANALYSIS]")
        if journal:
            meta_parts.append(f"Journal: {journal}")
        if doi:
            meta_parts.append(f"DOI: {doi}")
        meta_prefix = "; ".join(meta_parts)

        if abstract:
            snippet = f"{meta_prefix}. {abstract}" if meta_prefix else abstract
        elif meta_prefix:
            snippet = f"{title} ({meta_prefix})."
        else:
            continue

        pub_date = str(rec.get("firstPublicationDate") or rec.get("pubYear") or "").strip() or None
        parsed.append(
            {
                "title": title,
                "url": url,
                "snippet": snippet,
                "published_at": pub_date,
                "document_type": doc_type,
            }
        )
    return parsed


def retrieve_academic_sources(
    query: str,
    *,
    include_biomedical: bool = False,
    max_results: int = 4,
    timeout: httpx.Timeout | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, Any]]:
    """Retrieve scholarly evidence via OpenAlex (with Crossref fallback) and optional Europe PMC."""
    results = search_openalex_works(
        query,
        max_results=max_results,
        timeout=timeout,
        transport=transport,
    )
    if not results:
        results = search_crossref_works(
            query,
            max_results=max_results,
            timeout=timeout,
            transport=transport,
        )
    if include_biomedical:
        results.extend(
            search_europe_pmc(
                query,
                max_results=max_results,
                timeout=timeout,
                transport=transport,
            )
        )
    return results
