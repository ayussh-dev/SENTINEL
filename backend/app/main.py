"""
SENTINEL - Main FastAPI Application
AI-Powered Digital Fraud & Threat Intelligence Platform
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Histogram, generate_latest
from prometheus_client.core import CollectorRegistry
import structlog

from app.core.config import settings
from app.core.database import (
    init_db,
    close_db,
    init_neo4j,
    close_neo4j,
    check_postgres,
    check_neo4j,
    check_redis,
)
from app.core.security import oauth2_scheme
from app.api.v1 import auth, analysis, cases, graph, threat_intel, models, system, admin


# =============================================================================
# Structured Logging
# =============================================================================

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


# =============================================================================
# Prometheus Metrics
# =============================================================================

REGISTRY = CollectorRegistry()

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
    registry=REGISTRY,
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    registry=REGISTRY,
)

ACTIVE_CONNECTIONS = Counter(
    "websocket_connections_active",
    "Active WebSocket connections",
    registry=REGISTRY,
)


# =============================================================================
# Application Lifecycle
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager for startup/shutdown."""
    # Startup
    logger.info("Starting SENTINEL backend", version=settings.APP_VERSION)

    try:
        # Initialize databases
        await init_db()
        logger.info("PostgreSQL initialized")

        await init_neo4j()
        logger.info("Neo4j initialized")

        # Initialize Redis connection (verified on first use)
        logger.info("Redis connection configured")

        logger.info("SENTINEL backend startup complete")
    except Exception as e:
        logger.error("Startup failed", error=str(e))
        raise

    yield

    # Shutdown
    logger.info("Shutting down SENTINEL backend")

    try:
        await close_db()
        await close_neo4j()
        logger.info("Databases closed")
    except Exception as e:
        logger.error("Shutdown error", error=str(e))

    logger.info("SENTINEL backend shutdown complete")


# =============================================================================
# FastAPI Application
# =============================================================================

app = FastAPI(
    title="SENTINEL API",
    description="AI-Powered Digital Fraud & Threat Intelligence Platform",
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)


# =============================================================================
# Middleware
# =============================================================================

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL] if not settings.DEBUG else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

# GZip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Request ID & Metrics Middleware
@app.middleware("http")
async def add_request_id_and_metrics(request: Request, call_next):
    """Add request ID, structured logging, and Prometheus metrics."""
    import uuid
    import time

    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    start_time = time.time()

    # Add request ID to request state
    request.state.request_id = request_id

    # Structured logging
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        client_ip=request.client.host if request.client else None,
    )

    logger.info("Request started")

    try:
        response = await call_next(request)

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        # Record metrics
        duration = time.time() - start_time
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code,
        ).inc()
        REQUEST_LATENCY.labels(
            method=request.method,
            endpoint=request.url.path,
        ).observe(duration)

        logger.info(
            "Request completed",
            status_code=response.status_code,
            duration_ms=round(duration * 1000, 2),
        )

        return response
    except Exception as e:
        duration = time.time() - start_time
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            status=500,
        ).inc()
        logger.exception("Request failed", duration_ms=round(duration * 1000, 2))
        raise


# Rate Limiting Middleware (simple in-memory, use Redis in production)
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Basic rate limiting - replace with Redis-based for production."""
    if not settings.DEBUG:
        # TODO: Implement Redis-based rate limiting
        pass
    return await call_next(request)


# =============================================================================
# Exception Handlers
# =============================================================================

@app.exception_handler(404)
async def not_found_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "error": {
                "code": "NOT_FOUND",
                "message": "Resource not found",
            },
            "meta": {"request_id": getattr(request.state, "request_id", None)},
        },
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    logger.exception("Internal server error")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
            },
            "meta": {"request_id": getattr(request.state, "request_id", None)},
        },
    )


# =============================================================================
# API Routes
# =============================================================================

from app.api import websocket
from app.api.v1 import evidence

app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(analysis.router, prefix="/api/v1/analyze", tags=["Analysis"])
app.include_router(cases.router, prefix="/api/v1/cases", tags=["Cases"])
app.include_router(evidence.router, prefix="/api/v1/evidence", tags=["Evidence"])
app.include_router(graph.router, prefix="/api/v1/graph", tags=["Graph"])
app.include_router(threat_intel.router, prefix="/api/v1/threat-intel", tags=["Threat Intelligence"])
app.include_router(models.router, prefix="/api/v1/models", tags=["Models"])
app.include_router(system.router, prefix="/api/v1/system", tags=["System"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])

# WebSocket routes
app.include_router(websocket.router, prefix="/ws", tags=["WebSocket"])


# =============================================================================
# Root & Health Endpoints
# =============================================================================

@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint - API information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "AI-Powered Digital Fraud & Threat Intelligence Platform",
        "docs": "/docs",
        "health": "/api/v1/system/health",
    }


@app.get("/metrics", include_in_schema=False)
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(
        content=generate_latest(REGISTRY),
        media_type="text/plain",
    )


# =============================================================================
# WebSocket Endpoints (placeholder - implemented in respective modules)
# =============================================================================

# WebSocket routes are included in the respective module routers
# e.g., analysis.router includes /ws/analysis/{submission_id}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_config=None,  # Use structlog
    )