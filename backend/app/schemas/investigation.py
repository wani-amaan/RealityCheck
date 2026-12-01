"""Pydantic schemas for investigations, evidence, dashboard, and history."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.search import JurisdictionFocus, SearchDepth, SourceMode

ALLOWED_CATEGORIES = [
    "Science & Health",
    "Politics & Policy",
    "Economics & Business",
    "Technology & AI",
    "Climate & Energy",
    "Society & Culture",
    "Other",
]

ALLOWED_ASSESSMENTS = [
    "Strongly supported by retrieved evidence",
    "Partially supported",
    "Mixed evidence",
    "Not supported by retrieved evidence",
    "Insufficient evidence",
]


class InvestigationCreateRequest(BaseModel):
    """Payload submitted when creating a new claim investigation."""

    claim: str = Field(..., min_length=10, max_length=5000)
    category: str | None = Field(default=None, max_length=80)
    jurisdiction_focus: JurisdictionFocus = "auto"
    source_mode: SourceMode = "multi_source"
    search_depth: SearchDepth = "standard"
    days: int | None = Field(default=None, ge=1, le=3650)

    @field_validator("claim")
    @classmethod
    def validate_claim(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 10:
            raise ValueError("Claim must be at least 10 characters long.")
        if len(cleaned) > 5000:
            raise ValueError("Claim must not exceed 5000 characters.")
        return cleaned

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class EvidenceResponse(BaseModel):
    """Serialized evidence record returned with an investigation."""

    id: int
    investigation_id: int
    title: str
    publisher: str | None = None
    url: str
    published_at: str | None = None
    extracted_text: str
    classification: str
    explanation: str
    source_tier: str | None = None
    document_type: str | None = None
    jurisdiction: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InvestigationSummaryResponse(BaseModel):
    """Compact investigation representation for dashboard and history lists."""

    id: int
    user_id: int
    original_claim: str
    category: str | None = None
    summary: str
    assessment: str
    status: str
    evidence_count: int = 0
    created_at: datetime


class InvestigationDetailResponse(BaseModel):
    """Full investigation report including limitations and evidence items."""

    id: int
    user_id: int
    original_claim: str
    category: str | None = None
    summary: str
    assessment: str
    limitations: list[str]
    status: str
    created_at: datetime
    evidence_items: list[EvidenceResponse] = []

    model_config = ConfigDict(from_attributes=True)


class InvestigationListResponse(BaseModel):
    """Paginated investigation history response."""

    items: list[InvestigationSummaryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DashboardResponse(BaseModel):
    """Authenticated user dashboard overview."""

    user_name: str
    total_investigations: int
    completed_investigations: int = 0
    latest_assessments: list[str]
    recent_investigations: list[InvestigationSummaryResponse]
