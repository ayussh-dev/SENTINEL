"""
Model Schemas
Request/response models for model management endpoints.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ModelVersionBase(BaseModel):
    """Base model version schema."""
    module_name: str = Field(..., pattern="^(url_engine|message_engine|transaction_engine|graph_engine|risk_engine)$")
    version: str = Field(..., max_length=50)
    model_type: str = Field(..., max_length=50)
    framework: Optional[str] = None
    hyperparameters: dict = Field(default_factory=dict)
    training_config: dict = Field(default_factory=dict)
    metrics: dict = Field(default_factory=dict)
    evaluation_dataset: Optional[str] = None
    evaluation_date: Optional[datetime] = None
    mlflow_run_id: Optional[str] = None
    mlflow_experiment_id: Optional[str] = None
    artifact_path: Optional[str] = None


class ModelVersionCreate(ModelVersionBase):
    """Model version creation request."""
    pass


class ModelVersionResponse(ModelVersionBase):
    """Model version response."""
    id: UUID
    stage: str
    promoted_by: Optional[UUID]
    promoted_at: Optional[str]
    deprecated_at: Optional[str]
    deprecation_reason: Optional[str]
    created_at: str

    model_config = ConfigDict(from_attributes=True)


class ModelPromoteRequest(BaseModel):
    """Model promotion request."""
    stage: str = Field(..., pattern="^(staging|production|archived)$")
    config: dict = Field(default_factory=dict)


class ModelMetricsResponse(BaseModel):
    """Model metrics response."""
    module_name: str
    version: str
    period_days: int
    prediction_count: int
    prediction_distribution: dict
    avg_confidence: float
    avg_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float

    model_config = ConfigDict(from_attributes=True)


class DriftReportResponse(BaseModel):
    """Drift report response."""
    id: UUID
    module_name: str
    model_version: str
    drift_type: str
    feature_name: Optional[str]
    drift_score: float
    threshold: float
    is_drift_detected: bool
    reference_period_start: str
    reference_period_end: str
    current_period_start: str
    current_period_end: str
    details: dict
    created_at: str

    model_config = ConfigDict(from_attributes=True)