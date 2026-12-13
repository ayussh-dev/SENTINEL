"""
Threat Intelligence API Routes
Manage threat indicators and feeds.
"""
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permission
from app.models.threat_intel import ThreatIndicator, ThreatFeed
from app.models.user import User
from app.schemas.threat_intel import (
    ThreatIndicatorCreate,
    ThreatIndicatorResponse,
    ThreatFeedCreate,
    ThreatFeedResponse,
    STIXIngestRequest,
    TAXIIIngestRequest,
)

router = APIRouter(prefix="/threat-intel", tags=["Threat Intelligence"])


@router.get("/indicators", response_model=list[ThreatIndicatorResponse])
async def list_indicators(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
    indicator_type: str | None = Query(None),
    source: str | None = Query(None),
    is_active: bool | None = Query(None),
    tags: str | None = Query(None),
    malware_families: str | None = Query(None),
    threat_actors: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """
    List threat indicators with filtering.
    """
    query = select(ThreatIndicator)

    if indicator_type:
        query = query.where(ThreatIndicator.indicator_type == indicator_type)
    if source:
        query = query.where(ThreatIndicator.source == source)
    if is_active is not None:
        query = query.where(ThreatIndicator.is_active == is_active)
    if tags:
        tag_list = [t.strip() for t in tags.split(",")]
        query = query.where(ThreatIndicator.tags.op("&&")(tag_list))
    if malware_families:
        mf_list = [m.strip() for m in malware_families.split(",")]
        query = query.where(ThreatIndicator.malware_families.op("&&")(mf_list))
    if threat_actors:
        ta_list = [t.strip() for t in threat_actors.split(",")]
        query = query.where(ThreatIndicator.threat_actors.op("&&")(ta_list))

    query = query.order_by(ThreatIndicator.last_seen.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    indicators = result.scalars().all()

    return [ThreatIndicatorResponse.model_validate(i) for i in indicators]


@router.post("/indicators", response_model=ThreatIndicatorResponse, status_code=status.HTTP_201_CREATED)
async def create_indicator(
    indicator_data: ThreatIndicatorCreate,
    current_user: Annotated[User, Depends(require_permission("threat_intel:write"))],
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new threat indicator.
    """
    # Normalize value based on type
    normalized = indicator_data.value.lower().strip()

    indicator = ThreatIndicator(
        indicator_type=indicator_data.indicator_type,
        value=indicator_data.value,
        normalized_value=normalized,
        source=indicator_data.source,
        source_reference=indicator_data.source_reference,
        stix_object=indicator_data.stix_object,
        confidence=indicator_data.confidence,
        severity=indicator_data.severity,
        labels=indicator_data.labels,
        malware_families=indicator_data.malware_families,
        threat_actors=indicator_data.threat_actors,
        campaigns=indicator_data.campaigns,
        description=indicator_data.description,
        valid_from=indicator_data.valid_from,
        valid_until=indicator_data.valid_until,
    )
    db.add(indicator)
    await db.commit()
    await db.refresh(indicator)

    return ThreatIndicatorResponse.model_validate(indicator)


@router.get("/indicators/{indicator_id}", response_model=ThreatIndicatorResponse)
async def get_indicator(
    indicator_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    Get a threat indicator by ID.
    """
    indicator = await db.get(ThreatIndicator, indicator_id)
    if not indicator:
        raise HTTPException(status_code=404, detail="Indicator not found")

    return ThreatIndicatorResponse.model_validate(indicator)


@router.post("/feeds", response_model=ThreatFeedResponse, status_code=status.HTTP_201_CREATED)
async def create_feed(
    feed_data: ThreatFeedCreate,
    current_user: Annotated[User, Depends(require_permission("threat_intel:write"))],
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new threat feed configuration.
    """
    feed = ThreatFeed(
        name=feed_data.name,
        feed_type=feed_data.feed_type,
        url=feed_data.url,
        auth_config=feed_data.auth_config,
        schedule_cron=feed_data.schedule_cron,
        is_enabled=feed_data.is_enabled,
        config=feed_data.config,
    )
    db.add(feed)
    await db.commit()
    await db.refresh(feed)

    return ThreatFeedResponse.model_validate(feed)


@router.get("/feeds", response_model=list[ThreatFeedResponse])
async def list_feeds(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
    is_enabled: bool | None = Query(None),
):
    """
    List threat feed configurations.
    """
    query = select(ThreatFeed)
    if is_enabled is not None:
        query = query.where(ThreatFeed.is_enabled == is_enabled)

    result = await db.execute(query)
    feeds = result.scalars().all()

    return [ThreatFeedResponse.model_validate(f) for f in feeds]


@router.post("/ingest/stix")
async def ingest_stix(
    request: STIXIngestRequest,
    current_user: Annotated[User, Depends(require_permission("threat_intel:ingest"))],
    db: AsyncSession = Depends(get_db),
):
    """
    Ingest STIX 2.1 bundle.
    """
    # TODO: Implement STIX parsing and indicator extraction
    raise HTTPException(status_code=501, detail="Not implemented")


@router.post("/ingest/taxii")
async def ingest_taxii(
    request: TAXIIIngestRequest,
    current_user: Annotated[User, Depends(require_permission("threat_intel:ingest"))],
    db: AsyncSession = Depends(get_db),
):
    """
    Ingest from TAXII collection.
    """
    # TODO: Implement TAXII client
    raise HTTPException(status_code=501, detail="Not implemented")