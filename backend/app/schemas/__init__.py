"""
Schemas Package
Pydantic models for request/response validation and serialization.
"""
from app.schemas.auth import (
    UserCreate,
    UserUpdate,
    UserResponse,
    Token,
    TokenPair,
    LoginRequest,
    RefreshRequest,
)
from app.schemas.case import (
    CaseCreate,
    CaseUpdate,
    CaseResponse,
    CaseListResponse,
    CaseDetailResponse,
)
from app.schemas.evidence import (
    EvidenceCreate,
    EvidenceResponse,
    EvidenceListResponse,
)
from app.schemas.analysis import (
    URLAnalysisRequest,
    URLAnalysisResponse,
    MessageAnalysisRequest,
    MessageAnalysisResponse,
    TransactionAnalysisRequest,
    TransactionAnalysisResponse,
    AnalysisStatusResponse,
)
from app.schemas.graph import (
    GraphNodeResponse,
    GraphEdgeResponse,
    GraphSearchRequest,
    GraphSearchResponse,
    GraphPathRequest,
    GraphPathResponse,
    GraphNeighborsResponse,
    GraphClusterResponse,
)
from app.schemas.threat_intel import (
    ThreatIndicatorCreate,
    ThreatIndicatorResponse,
    ThreatFeedCreate,
    ThreatFeedResponse,
)
from app.schemas.model import (
    ModelVersionCreate,
    ModelVersionResponse,
    ModelPromoteRequest,
    ModelMetricsResponse,
    DriftReportResponse,
)
from app.schemas.system import (
    HealthResponse,
    SystemMetricsResponse,
)
from app.schemas.common import (
    PaginationParams,
    PaginatedResponse,
    ErrorResponse,
    SuccessResponse,
)

__all__ = [
    # Auth
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "Token",
    "TokenPair",
    "LoginRequest",
    "RefreshRequest",
    # Case
    "CaseCreate",
    "CaseUpdate",
    "CaseResponse",
    "CaseListResponse",
    "CaseDetailResponse",
    # Evidence
    "EvidenceCreate",
    "EvidenceResponse",
    "EvidenceListResponse",
    # Analysis
    "URLAnalysisRequest",
    "URLAnalysisResponse",
    "MessageAnalysisRequest",
    "MessageAnalysisResponse",
    "TransactionAnalysisRequest",
    "TransactionAnalysisResponse",
    "AnalysisStatusResponse",
    # Graph
    "GraphNodeResponse",
    "GraphEdgeResponse",
    "GraphSearchRequest",
    "GraphSearchResponse",
    "GraphPathRequest",
    "GraphPathResponse",
    "GraphNeighborsResponse",
    "GraphClusterResponse",
    # Threat Intel
    "ThreatIndicatorCreate",
    "ThreatIndicatorResponse",
    "ThreatFeedCreate",
    "ThreatFeedResponse",
    # Model
    "ModelVersionCreate",
    "ModelVersionResponse",
    "ModelPromoteRequest",
    "ModelMetricsResponse",
    "DriftReportResponse",
    # System
    "HealthResponse",
    "SystemMetricsResponse",
    # Common
    "PaginationParams",
    "PaginatedResponse",
    "ErrorResponse",
    "SuccessResponse",
]