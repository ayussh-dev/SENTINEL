"""
Evidence Models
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
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EvidenceType(str, enum.Enum):
    """Evidence type enumeration."""
    URL = "url"
    EMAIL = "email"
    SMS = "sms"
    TRANSACTION = "transaction"
    FILE = "file"
    INDICATOR = "indicator"
    RAW_TEXT = "raw_text"


class Evidence(Base):
    """Evidence submitted for analysis."""

    __tablename__ = "evidence"

    id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    case_id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    evidence_type: Mapped[EvidenceType] = mapped_column(
        Enum(EvidenceType, native_enum=False),
        nullable=False,
        index=True,
    )
    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    raw_content: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )
    normalized_content: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    provenance: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    file_path: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    file_hash: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    file_size: Mapped[int | None] = mapped_column(
        nullable=True,
    )
    mime_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    submitted_by: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="pending",
        index=True,
    )
    processing_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    case: Mapped["Case"] = relationship("Case", back_populates="evidence")
    analysis_results: Mapped[list["AnalysisResult"]] = relationship(
        "AnalysisResult",
        back_populates="evidence",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Evidence(id={self.id}, type={self.evidence_type}, status={self.processing_status})>"