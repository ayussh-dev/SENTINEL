"""
System API Routes
Health checks, metrics, and version info.
"""
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import check_neo4j, check_postgres, check_redis, get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.system import HealthCheck, HealthResponse, SystemMetricsResponse

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db: AsyncSession = Depends(get_db),
):
    """
    Comprehensive health check for all dependencies.
    """
    checks = {}

    # Check PostgreSQL
    pg_healthy = await check_postgres()
    checks["database"] = HealthCheck(
        status="healthy" if pg_healthy else "unhealthy",
        message="PostgreSQL connection OK" if pg_healthy else "PostgreSQL connection failed",
    )

    # Check Neo4j
    neo4j_healthy = await check_neo4j()
    checks["graph"] = HealthCheck(
        status="healthy" if neo4j_healthy else "unhealthy",
        message="Neo4j connection OK" if neo4j_healthy else "Neo4j connection failed",
    )

    # Check Redis
    redis_healthy = await check_redis()
    checks["cache"] = HealthCheck(
        status="healthy" if redis_healthy else "unhealthy",
        message="Redis connection OK" if redis_healthy else "Redis connection failed",
    )

    # Check MLflow (optional)
    checks["mlflow"] = HealthCheck(
        status="healthy",
        message="MLflow not checked in basic health",
    )

    # Overall status
    all_healthy = all(c.status == "healthy" for c in checks.values())
    overall_status = "healthy" if all_healthy else "degraded"

    return HealthResponse(
        status=overall_status,
        version=settings.APP_VERSION,
        uptime_seconds=0,  # TODO: Track actual uptime
        checks=checks,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/metrics", response_model=SystemMetricsResponse)
async def system_metrics(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    Get system metrics (requires authentication).
    """
    # TODO: Implement actual metrics collection
    return SystemMetricsResponse(
        requests_per_second=0.0,
        avg_latency_ms=0.0,
        error_rate=0.0,
        active_connections=0,
        queue_depth=0,
        db_connections=0,
        cache_hit_rate=0.0,
    )


@router.get("/version")
async def version_info():
    """
    Get version information.
    """
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }