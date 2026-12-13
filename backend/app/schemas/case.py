"""
Case Schemas
Request/response models for case management endpoints.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CaseBase(BaseModel):
    """Base case schema."""
    title: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    priority: int = 0
    due_date: Optional[datetime] = None


class CaseCreate(CaseBase):
    """Case creation request."""
    evidence_ids: list[UUID] = Field(default_factory=list)
    assignee_id: Optional[UUID] = None


class CaseUpdate(BaseModel):
    """Case update request."""
    title: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(open|triage|investigating|closed|false_positive)$")
    risk_level: Optional[str] = Field(None, pattern="^(critical|high|medium|low|informational)$")
    risk_score: Optional[float] = Field(None, ge=0, le=100)
    risk_assessment: Optional[dict] = None
    tags: Optional[list[str]] = None
    priority: Optional[int] = None
    due_date: Optional[datetime] = None
    assignee_id: Optional[UUID] = None


class CaseResponse(BaseModel):
    """Case list response."""
    id: UUID
    case_number: str
    title: Optional[str]
    status: str
    risk_level: Optional[str]
    risk_score: Optional[float]
    creator_name: Optional[str] = None
    assignee_name: Optional[str] = None
    evidence_count: int = 0
    analysis_count: int = 0
    created_at: str
    updated_at: str

    model_config = ConfigDict(from_attributes=True)


class CaseDetailResponse(CaseResponse):
    """Case detail response with full data."""
    description: Optional[str]
    creator_id: UUID
    assignee_id: Optional[UUID]
    risk_assessment: Optional[dict]
    tags: list[str]
    priority: int
    due_date: Optional[str]
    closed_at: Optional[str]
    closed_by: Optional[UUID]
    closure_reason: Optional[str]
    evidence: list[dict] = []

    model_config = ConfigDict(from_attributes=True)


class CaseListResponse(BaseModel):
    """Paginated case list response."""
    data: list[CaseResponse]
    pagination: dict
    meta: dict

    model_config = ConfigDict(from_attributes=True)