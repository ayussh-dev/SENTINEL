"""
Base Intelligence Module
Abstract base class for all intelligence modules.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict


@dataclass
class AnalysisRequest:
    """Base request for all analysis types."""
    submission_id: UUID = field(default_factory=uuid4)
    raw_input: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    options: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    """Base result for all analysis types."""
    submission_id: UUID
    module_name: str
    model_version: str
    prediction: Dict[str, Any]
    confidence: float
    indicators: List[Dict[str, Any]] = field(default_factory=list)
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    processing_time_ms: int = 0
    warnings: List[str] = field(default_factory=list)
    analyzed_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class GraphEntities:
    """Entities extracted for graph ingestion."""
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    relationships: List[Dict[str, Any]] = field(default_factory=list)


class IntelligenceModule(ABC):
    """Base class for all intelligence modules."""

    @property
    @abstractmethod
    def module_name(self) -> str:
        """Unique module identifier (e.g., 'url_engine')."""
        pass

    @property
    @abstractmethod
    def supported_input_types(self) -> List[str]:
        """List of evidence types this module can process."""
        pass

    @abstractmethod
    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        """Analyze input and return structured result."""
        pass

    @abstractmethod
    def extract_graph_entities(self, request: AnalysisRequest, result: AnalysisResult) -> GraphEntities:
        """Extract entities and relationships for graph ingestion."""
        pass

    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """Return model metadata (version, type, metrics)."""
        pass

    async def validate_input(self, request: AnalysisRequest) -> bool:
        """Validate input before analysis. Override for custom validation."""
        return True

    async def preprocess(self, request: AnalysisRequest) -> AnalysisRequest:
        """Preprocess input before analysis. Override for custom preprocessing."""
        return request

    async def postprocess(self, request: AnalysisRequest, result: AnalysisResult) -> AnalysisResult:
        """Postprocess result. Override for custom postprocessing."""
        return result


# Pydantic schemas for API
class AnalysisSubmissionRequest(BaseModel):
    """API request for submitting analysis."""
    evidence_type: str
    raw_content: Dict[str, Any]
    source: str = "api"
    provenance: Dict[str, Any] = {}
    options: Dict[str, Any] = {}

    model_config = ConfigDict(from_attributes=True)


class AnalysisSubmissionResponse(BaseModel):
    """API response for analysis submission."""
    submission_id: UUID
    status: str  # pending, processing, completed, failed
    message: str

    model_config = ConfigDict(from_attributes=True)


class AnalysisStatusResponse(BaseModel):
    """API response for analysis status."""
    submission_id: UUID
    status: str
    progress: int
    stage: Optional[str] = None
    message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)