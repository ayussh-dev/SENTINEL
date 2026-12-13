"""
Evidence Schemas
Request/response models for evidence endpoints.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EvidenceBase(BaseModel):
    """Base evidence schema."""
    evidence_type: str = Field(..., pattern="^(url|email|sms|transaction|file|indicator|raw_text)$")
    source: str = Field(..., max_length=100)
    raw_content: dict
    provenance: dict = Field(default_factory=dict)


class EvidenceCreate(EvidenceBase):
    """Evidence creation request."""
    case_id: UUID


class EvidenceResponse(BaseModel):
    """Evidence response."""
    id: UUID
    case_id: UUID
    evidence_type: str
    source: str
    raw_content: dict
    normalized_content: Optional[dict]
    provenance: dict
    file_path: Optional[str]
    file_hash: Optional[str]
    file_size: Optional[int]
    mime_type: Optional[str]
    submitted_by: UUID
    submitted_at: str
    processed_at: Optional[str]
    processing_status: str
    processing_error: Optional[str]
    analysis_results: list[dict] = []

    model_config = ConfigDict(from_attributes=True)


class EvidenceListResponse(BaseModel):
    """Paginated evidence list response."""
    data: list[EvidenceResponse]
    pagination: dict
    meta: dict

    model_config = ConfigDict(from_attributes=True)