"""
System Schemas
Request/response models for system endpoints.
"""
from typing import Optional
from pydantic import BaseModel, ConfigDict


class HealthCheck(BaseModel):
    """Individual health check."""
    status: str  # healthy, degraded, unhealthy
    message: Optional[str] = None


class HealthResponse(BaseModel):
    """System health response."""
    status: str  # healthy, degraded, unhealthy
    version: str
    uptime_seconds: float
    checks: dict[str, HealthCheck]
    timestamp: str

    model_config = ConfigDict(from_attributes=True)


class SystemMetricsResponse(BaseModel):
    """System metrics response."""
    requests_per_second: float
    avg_latency_ms: float
    error_rate: float
    active_connections: int
    queue_depth: int
    db_connections: int
    cache_hit_rate: float

    model_config = ConfigDict(from_attributes=True)