"""
Threat Intelligence Models
"""
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ThreatIndicator(Base):
    """Threat intelligence indicator."""

    __tablename__ = "threat_indicators"

    id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    indicator_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )
    value: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    normalized_value: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        index=True,
    )
    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )
    source_reference: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    stix_object: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    confidence: Mapped[float] = mapped_column(
        nullable=False,
        default=0.5,
    )
    severity: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )
    tags: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )
    malware_families: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )
    threat_actors: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )
    campaigns: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint("indicator_type", "normalized_value", "source", name="uq_indicator_source"),
        Index("ix_threat_indicators_type_value", "indicator_type", "normalized_value"),
        Index("ix_threat_indicators_active_expires", "is_active", "expires_at"),
    )

    def __repr__(self) -> str:
        return f"<ThreatIndicator(id={self.id}, type={self.indicator_type}, value={self.value[:50]})>"


class ThreatFeed(Base):
    """Threat intelligence feed configuration."""

    __tablename__ = "threat_feeds"

    id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )
    feed_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    auth_config: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    schedule_cron: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    is_enabled: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        index=True,
    )
    last_fetched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_success_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    consecutive_failures: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )
    config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<ThreatFeed(id={self.id}, name={self.name}, type={self.feed_type})>"