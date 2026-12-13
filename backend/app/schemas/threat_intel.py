"""
Threat Intelligence Schemas
Request/response models for threat intelligence endpoints.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ThreatIndicatorBase(BaseModel):
    """Base threat indicator schema."""
    indicator_type: str = Field(..., max_length=50)
    value: str = Field(..., max_length=500)
    source: str = Field(..., max_length=100)
    confidence: float = Field(0.5, ge=0, le=1)
    severity: Optional[str] = Field(None, pattern="^(critical|high|medium|low)$")
    labels: list[str] = Field(default_factory=list)
    malware_families: list[str] = Field(default_factory=list)
    threat_actors: list[str] = Field(default_factory=list)
    campaigns: list[str] = Field(default_factory=list)
    description: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None


class ThreatIndicatorCreate(ThreatIndicatorBase):
    """Threat indicator creation request."""
    source_reference: Optional[str] = None
    stix_object: Optional[dict] = None


class ThreatIndicatorResponse(ThreatIndicatorBase):
    """Threat indicator response."""
    id: UUID
    normalized_value: str
    stix_object: Optional[dict]
    first_seen: str
    last_seen: str
    expires_at: Optional[str]
    is_active: bool
    created_at: str
    updated_at: str

    model_config = ConfigDict(from_attributes=True)


class ThreatFeedBase(BaseModel):
    """Base threat feed schema."""
    name: str = Field(..., max_length=100)
    feed_type: str = Field(..., pattern="^(phishtank|openphish|urlhaus|stix|taxii)$")
    url: str = Field(..., max_length=500)
    schedule_cron: Optional[str] = None
    is_enabled: bool = True
    config: dict = Field(default_factory=dict)


class ThreatFeedCreate(ThreatFeedBase):
    """Threat feed creation request."""
    auth_config: Optional[dict] = None


class ThreatFeedResponse(ThreatFeedBase):
    """Threat feed response."""
    id: UUID
    auth_config: Optional[dict]
    last_fetched_at: Optional[str]
    last_success_at: Optional[str]
    last_error: Optional[str]
    consecutive_failures: int
    created_at: str
    updated_at: str

    model_config = ConfigDict(from_attributes=True)


class STIXIngestRequest(BaseModel):
    """STIX bundle ingestion request."""
    bundle: dict  # STIX 2.1 Bundle
    source: str = "stix_feed"


class TAXIIIngestRequest(BaseModel):
    """TAXII collection ingestion request."""
    collection_id: str
    limit: int = Field(1000, ge=1, le=10000)