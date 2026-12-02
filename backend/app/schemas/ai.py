"""Pydantic schemas enforcing strict AI structured analysis output."""

from enum import Enum
import re
from pydantic import BaseModel, Field, field_validator


class EvidenceClassification(str, Enum):
    """Allowed per-source evidence classifications."""

    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    CONTEXTUAL = "contextual"
    INSUFFICIENT = "insufficient"


class OverallAssessment(str, Enum):
    """Allowed overall investigation assessments."""

    STRONGLY_SUPPORTED = "Strongly supported by retrieved evidence"
    PARTIALLY_SUPPORTED = "Partially supported"
    MIXED = "Mixed evidence"
    NOT_SUPPORTED = "Not supported by retrieved evidence"
    INSUFFICIENT = "Insufficient evidence"


class AIEvidenceItem(BaseModel):
    """Structured evidence classification tied to a retrieved source URL."""

    source_url: str = Field(..., min_length=1, max_length=1000)
    classification: EvidenceClassification
    extracted_text: str = Field(..., min_length=1, max_length=1500)
    explanation: str = Field(..., min_length=1, max_length=1500)

    @field_validator("source_url", "extracted_text", "explanation")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned


class AIAnalysisPayload(BaseModel):
    """Validated JSON structure expected from the LLM provider."""

    summary: str = Field(..., min_length=10, max_length=4000)
    assessment: OverallAssessment
    limitations: list[str] = Field(..., min_length=1, max_length=12)
    evidence: list[AIEvidenceItem] = Field(..., min_length=1, max_length=12)

    @field_validator("summary")
    @classmethod
    def clean_summary(cls, value: str) -> str:
        paragraphs = [
            " ".join(chunk.split())
            for chunk in re.split(r"\r?\n\s*\r?\n", value.strip())
            if chunk.strip()
        ]
        cleaned = "\n\n".join(paragraphs)
        if len(cleaned) < 10:
            raise ValueError("AI summary is too short.")
        return cleaned

    @field_validator("limitations")
    @classmethod
    def clean_limitations(cls, items: list[str]) -> list[str]:
        cleaned = [" ".join(item.strip().split()) for item in items if item and item.strip()]
        if not cleaned:
            raise ValueError("At least one limitation must be provided.")
        return cleaned
