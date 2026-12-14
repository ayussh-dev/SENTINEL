"""
Model Registry Models (MLOps)
"""
import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ModelStage(str, enum.Enum):
    """Model stage enumeration."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"


class AnalysisModule(str, enum.Enum):
    """Analysis module enumeration."""
    URL_ENGINE = "url_engine"
    MESSAGE_ENGINE = "message_engine"
    TRANSACTION_ENGINE = "transaction_engine"
    GRAPH_ENGINE = "graph_engine"
    RISK_ENGINE = "risk_engine"


class ModelVersion(Base):
    """Model version metadata."""

    __tablename__ = "model_versions"

    id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    module_name: Mapped[AnalysisModule] = mapped_column(
        Enum(AnalysisModule, native_enum=False),
        nullable=False,
        index=True,
    )
    version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    model_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    framework: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    hyperparameters: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    training_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    metrics: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    evaluation_dataset: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    evaluation_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    mlflow_run_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )
    mlflow_experiment_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    artifact_path: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    stage: Mapped[ModelStage] = mapped_column(
        Enum(ModelStage, native_enum=False),
        nullable=False,
        default=ModelStage.DEVELOPMENT,
        index=True,
    )
    promoted_by: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    promoted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deprecated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deprecation_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    promoted_by_user: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=[promoted_by],
        back_populates="promoted_models",
    )
    deployments: Mapped[list["ModelDeployment"]] = relationship(
        "ModelDeployment",
        back_populates="model_version",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("module_name", "version", name="uq_model_module_version"),
        Index("ix_model_versions_module_stage", "module_name", "stage"),
    )

    def __repr__(self) -> str:
        return f"<ModelVersion(module={self.module_name}, version={self.version}, stage={self.stage})>"


class ModelDeployment(Base):
    """Model deployment tracking."""

    __tablename__ = "model_deployments"

    id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    model_version_id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("model_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    environment: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )
    deployed_by: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    deployed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    rolled_back_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    rolled_back_by: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    rollback_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
    )
    config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )

    # Relationships
    model_version: Mapped["ModelVersion"] = relationship("ModelVersion", back_populates="deployments")
    deployed_by_user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[deployed_by],
        back_populates="deployments",
    )
    rolled_back_by_user: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=[rolled_back_by],
    )

    __table_args__ = (
        Index("ix_model_deployments_env_active", "environment", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<ModelDeployment(id={self.id}, model_version_id={self.model_version_id}, env={self.environment})>"


class PredictionLog(Base):
    """Prediction log for monitoring (partitioned by time)."""

    __tablename__ = "prediction_logs"

    id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    analysis_result_id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("analysis_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    module_name: Mapped[AnalysisModule] = mapped_column(
        Enum(AnalysisModule, native_enum=False),
        nullable=False,
        index=True,
    )
    model_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )
    input_features: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )
    prediction: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )
    confidence: Mapped[float] = mapped_column(
        nullable=False,
    )
    latency_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    request_metadata: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    __table_args__ = (
        Index("ix_prediction_logs_module_version_created", "module_name", "model_version", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<PredictionLog(id={self.id}, module={self.module_name}, version={self.model_version})>"


class DriftReport(Base):
    """Data drift monitoring report."""

    __tablename__ = "drift_reports"

    id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    module_name: Mapped[AnalysisModule] = mapped_column(
        Enum(AnalysisModule, native_enum=False),
        nullable=False,
        index=True,
    )
    model_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )
    drift_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    feature_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    drift_score: Mapped[float] = mapped_column(
        nullable=False,
    )
    threshold: Mapped[float] = mapped_column(
        nullable=False,
    )
    is_drift_detected: Mapped[bool] = mapped_column(
        nullable=False,
        index=True,
    )
    reference_period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    reference_period_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    current_period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    current_period_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    details: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    __table_args__ = (
        Index("ix_drift_reports_module_version_detected", "module_name", "model_version", "is_drift_detected"),
    )

    def __repr__(self) -> str:
        return f"<DriftReport(module={self.module_name}, version={self.model_version}, drift={self.drift_type}, detected={self.is_drift_detected})>"