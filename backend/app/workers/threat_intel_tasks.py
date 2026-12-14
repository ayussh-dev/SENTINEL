"""
Threat Intelligence Celery Tasks
Feed polling, STIX/TAXII ingestion, indicator management.
"""
import asyncio
import hashlib
import httpx
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

from celery import shared_task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import settings
from app.models.threat_intel import ThreatIndicator, ThreatFeed


# PhishTank feed processing
PHISHTANK_URL = "https://data.phishtank.com/data/online-valid.csv"
OPENPHISH_URL = "https://openphish.com/feed.txt"
URLHAUS_URL = "https://urlhaus.abuse.ch/downloads/csv/"


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def poll_phishtank_task(self):
    """Poll PhishTank feed for new phishing URLs."""
    return asyncio.run(_poll_phishtank_async())


async def _poll_phishtank_async():
    """Fetch and process PhishTank CSV feed."""
    if not settings.PHISHTANK_API_KEY:
        return {"status": "skipped", "reason": "No API key configured"}

    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.get(PHISHTANK_URL)
            response.raise_for_status()
        except Exception as e:
            return {"status": "error", "error": str(e)}

    # Parse CSV
    import csv
    import io
    content = response.text
    reader = csv.DictReader(io.StringIO(content))

    indicators = []
    for row in reader:
        url = row.get("url", "").strip()
        if not url:
            continue

        # Normalize URL
        from urllib.parse import urlparse
        parsed = urlparse(url)
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

        # Create indicator
        indicators.append({
            "indicator_type": "url",
            "value": url,
            "normalized_value": normalized,
            "source": "phishtank",
            "source_reference": row.get("phish_id", ""),
            "confidence": 0.95,
            "severity": "high",
            "labels": ["phishing"],
            "first_seen": datetime.now(timezone.utc),
            "last_seen": datetime.now(timezone.utc),
        })

    # Store indicators
    stored = await _store_indicators(indicators)
    return {"status": "completed", "fetched": len(indicators), "stored": stored}


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def poll_openphish_task(self):
    """Poll OpenPhish feed for new phishing URLs."""
    return asyncio.run(_poll_openphish_async())


async def _poll_openphish_async():
    """Fetch and process OpenPhish text feed."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.get(OPENPHISH_URL)
            response.raise_for_status()
        except Exception as e:
            return {"status": "error", "error": str(e)}

    indicators = []
    for line in response.text.strip().split("\n"):
        url = line.strip()
        if not url:
            continue

        from urllib.parse import urlparse
        parsed = urlparse(url)
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

        indicators.append({
            "indicator_type": "url",
            "value": url,
            "normalized_value": normalized,
            "source": "openphish",
            "source_reference": url,
            "confidence": 0.9,
            "severity": "high",
            "labels": ["phishing"],
            "first_seen": datetime.now(timezone.utc),
            "last_seen": datetime.now(timezone.utc),
        })

    stored = await _store_indicators(indicators)
    return {"status": "completed", "fetched": len(indicators), "stored": stored}


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def poll_urlhaus_task(self):
    """Poll URLhaus feed for malware URLs."""
    return asyncio.run(_poll_urlhaus_async())


async def _poll_urlhaus_async():
    """Fetch and process URLhaus CSV feed."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.get(URLHAUS_URL)
            response.raise_for_status()
        except Exception as e:
            return {"status": "error", "error": str(e)}

    import csv
    import io
    content = response.text
    reader = csv.DictReader(io.StringIO(content))

    indicators = []
    for row in reader:
        url = row.get("url", "").strip()
        if not url:
            continue

        from urllib.parse import urlparse
        parsed = urlparse(url)
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

        indicators.append({
            "indicator_type": "url",
            "value": url,
            "normalized_value": normalized,
            "source": "urlhaus",
            "source_reference": row.get("id", ""),
            "confidence": 0.95,
            "severity": "critical",
            "labels": ["malware", "urlhaus"],
            "malware_families": [row.get("threat", "")] if row.get("threat") else [],
            "first_seen": datetime.now(timezone.utc),
            "last_seen": datetime.now(timezone.utc),
        })

    stored = await _store_indicators(indicators)
    return {"status": "completed", "fetched": len(indicators), "stored": stored}


@shared_task(bind=True, max_retries=2, default_retry_delay=600)
def ingest_stix_bundle_task(self, bundle: Dict[str, Any]):
    """Ingest STIX 2.1 bundle."""
    return asyncio.run(_ingest_stix_bundle_async(bundle))


async def _ingest_stix_bundle_async(bundle: Dict[str, Any]):
    """Process STIX 2.1 bundle and extract indicators."""
    from stix2 import parse

    try:
        stix_objects = parse(bundle, version="2.1")
    except Exception as e:
        return {"status": "error", "error": f"STIX parse error: {str(e)}"}

    indicators = []
    for obj in stix_objects:
        if obj.get("type") == "indicator":
            pattern = obj.get("pattern", "")
            # Extract value from STIX pattern (simplified)
            # Pattern format: "[url:value = 'http://example.com']"
            import re
            match = re.search(r"=\s*'([^']+)'", pattern)
            value = match.group(1) if match else pattern

            indicators.append({
                "indicator_type": obj.get("indicator_types", ["unknown"])[0],
                "value": value,
                "normalized_value": value.lower(),
                "source": "stix_feed",
                "source_reference": obj.get("id", ""),
                "stix_object": dict(obj),
                "confidence": obj.get("confidence", 0.5),
                "severity": "medium",
                "labels": obj.get("labels", []),
                "first_seen": datetime.now(timezone.utc),
                "last_seen": datetime.now(timezone.utc),
            })

    stored = await _store_indicators(indicators)
    return {"status": "completed", "ingested": len(indicators), "stored": stored}


async def _store_indicators(indicators: List[Dict[str, Any]]) -> int:
    """Store indicators in database with deduplication."""
    stored = 0
    async with get_db() as db:
        for ind in indicators:
            # Check if exists
            result = await db.execute(
                select(ThreatIndicator).where(
                    ThreatIndicator.indicator_type == ind["indicator_type"],
                    ThreatIndicator.normalized_value == ind["normalized_value"],
                    ThreatIndicator.source == ind["source"],
                )
            )
            existing = result.scalar_one_or_none()

            if existing:
                # Update last_seen
                existing.last_seen = datetime.now(timezone.utc)
                existing.confidence = max(existing.confidence, ind.get("confidence", 0.5))
                await db.commit()
            else:
                indicator = ThreatIndicator(**ind)
                db.add(indicator)
                await db.commit()
                stored += 1

    return stored


@shared_task(bind=True, max_retries=2, default_retry_delay=300)
def cleanup_expired_indicators_task(self):
    """Clean up expired threat indicators."""
    return asyncio.run(_cleanup_expired_indicators_async())


async def _cleanup_expired_indicators_async():
    """Mark expired indicators as inactive."""
    async with get_db() as db:
        result = await db.execute(
            select(ThreatIndicator).where(
                ThreatIndicator.expires_at.isnot(None),
                ThreatIndicator.expires_at < datetime.now(timezone.utc),
                ThreatIndicator.is_active == True,
            )
        )
        expired = result.scalars().all()

        count = 0
        for indicator in expired:
            indicator.is_active = False
            count += 1

        await db.commit()
        return {"status": "completed", "expired_count": count}


@shared_task(bind=True, max_retries=1, default_retry_delay=300)
def update_feed_status_task(self, feed_id: str, success: bool, error: str | None = None):
    """Update threat feed last fetch status."""
    return asyncio.run(_update_feed_status_async(feed_id, success, error))


async def _update_feed_status_async(feed_id: str, success: bool, error: str | None = None):
    """Update threat feed last fetch timestamp."""
    from uuid import UUID
    async with get_db() as db:
        feed = await db.get(ThreatFeed, UUID(feed_id))
        if not feed:
            return {"status": "error", "error": "Feed not found"}

        if success:
            feed.last_success_at = datetime.now(timezone.utc)
            feed.last_error = None
            feed.consecutive_failures = 0
        else:
            feed.last_error = error
            feed.consecutive_failures += 1

        feed.last_fetched_at = datetime.now(timezone.utc)
        await db.commit()

        return {"status": "completed", "feed_id": str(feed.id)}