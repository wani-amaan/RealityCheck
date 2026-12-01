"""Pydantic schemas for external web search retrieval."""

from pydantic import BaseModel, Field, field_validator


class SearchQueryRequest(BaseModel):
    """Request payload for querying the external search service."""

    query: str = Field(..., min_length=3, max_length=5000)
    max_results: int = Field(default=7, ge=5, le=8)

    @field_validator("query")
    @classmethod
    def clean_query(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 3:
            raise ValueError("Search query must be at least 3 characters long.")
        return cleaned


class SearchResultItem(BaseModel):
    """Normalized, deduplicated search result retrieved from an external provider."""

    title: str
    url: str
    publisher: str
    snippet: str
    published_at: str | None = None
    source_tier: str | None = None
    document_type: str | None = None
    jurisdiction: str | None = None


class SearchQueryResponse(BaseModel):
    """Response payload containing deduplicated search results."""

    query: str
    provider: str
    total_results: int
    results: list[SearchResultItem]
