"""
Analysis Results Models
"""
import enum
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AnalysisModule(str, enum.Enum):
    """Analysis module enumeration."""
    URL_ENGINE = "url_engine"
    MESSAGE_ENGINE = "message_engine"
    TRANSACTION_ENGINE = "transaction_engine"
    GRAPH_ENGINE = "graph_engine"
    RISK_ENGINE = "risk_engine"


class AnalysisResult(Base):
    """Analysis result for a piece of evidence."""

    __tablename__ = "analysis_results"

    id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    evidence_id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence.id", ondelete="CASCADE"),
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
    )
    model_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    prediction: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )
    confidence: Mapped[float] = mapped_column(
        nullable=False,
    )
    indicators: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )
    evidence: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )
    feature_vector: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    processing_time_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    warnings: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )
    analyzed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    # Relationships
    evidence: Mapped["Evidence"] = relationship("Evidence", back_populates="analysis_results")

    def __repr__(self) -> str:
        return f"<AnalysisResult(id={self.id}, module={self.module_name}, model={self.model_version})>"