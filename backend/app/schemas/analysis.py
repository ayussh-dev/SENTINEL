"""
Analysis Schemas
Request/response models for analysis endpoints.
"""
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class AnalysisOptions(BaseModel):
    """Common analysis options."""
    check_threat_intel: bool = True


class URLAnalysisOptions(AnalysisOptions):
    """URL analysis specific options."""
    follow_redirects: bool = True
    max_redirects: int = Field(5, ge=0, le=20)
    timeout_seconds: int = Field(10, ge=1, le=60)
    extract_cert: bool = False


class MessageAnalysisOptions(AnalysisOptions):
    """Message analysis specific options."""
    extract_urls: bool = True
    analyze_urls: bool = True
    ner_model: str = "en_core_web_sm"


class TransactionAnalysisOptions(AnalysisOptions):
    """Transaction analysis specific options."""
    models: list[str] = Field(default_factory=lambda: ["isolation_forest", "xgboost"])
    threshold_percentile: int = Field(95, ge=50, le=99)


class URLAnalysisRequest(BaseModel):
    """URL analysis request."""
    url: HttpUrl
    options: URLAnalysisOptions = Field(default_factory=URLAnalysisOptions)
    metadata: dict = Field(default_factory=dict)


class MessageAnalysisRequest(BaseModel):
    """Message analysis request."""
    content: str = Field(..., min_length=1, max_length=50000)
    content_type: str = Field("email", pattern="^(email|sms)$")
    headers: dict = Field(default_factory=dict)
    options: MessageAnalysisOptions = Field(default_factory=MessageAnalysisOptions)
    metadata: dict = Field(default_factory=dict)


class TransactionAnalysisRequest(BaseModel):
    """Transaction analysis request."""
    transactions: list[dict] = Field(..., min_length=1)
    account_profile: dict
    options: TransactionAnalysisOptions = Field(default_factory=TransactionAnalysisOptions)
    metadata: dict = Field(default_factory=dict)


class Indicator(BaseModel):
    """Detected indicator."""
    type: str
    name: str
    value: str
    description: str
    severity: str
    source: Optional[str] = None
    confidence: Optional[float] = None
    spans: Optional[list[dict]] = None


class EvidenceItem(BaseModel):
    """Supporting evidence."""
    type: str
    source: str
    details: str


class ExtractedEntities(BaseModel):
    """Extracted entities from analysis."""
    pass  # Module-specific


class URLAnalysisResponse(BaseModel):
    """URL analysis response."""
    submission_id: UUID
    status: str
    analysis: Optional[dict] = None
    error: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class MessageAnalysisResponse(BaseModel):
    """Message analysis response."""
    submission_id: UUID
    status: str
    analysis: Optional[dict] = None
    error: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class TransactionAnalysisResponse(BaseModel):
    """Transaction analysis response."""
    submission_id: UUID
    status: str
    analysis: Optional[dict] = None
    error: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AnalysisStatusResponse(BaseModel):
    """Analysis status response."""
    submission_id: UUID
    status: str  # pending, processing, completed, failed
    progress: int
    started_at: str
    completed_at: Optional[str] = None
    error: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AnalysisResultDetail(BaseModel):
    """Detailed analysis result for case view."""
    module: str
    prediction: str
    confidence: float
    model_version: str
    indicators: list[Indicator] = []
    evidence: list[EvidenceItem] = []
    analyzed_at: str

    model_config = ConfigDict(from_attributes=True)