"""
Application Configuration
Centralized settings management using Pydantic Settings.
"""
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # =========================================================================
    # APPLICATION
    # =========================================================================
    APP_NAME: str = "SENTINEL"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development, staging, production
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # =========================================================================
    # SECURITY & AUTHENTICATION
    # =========================================================================
    SECRET_KEY: str = Field(..., min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Argon2id password hashing
    ARGON2_MEMORY_COST: int = 102400  # KB
    ARGON2_TIME_COST: int = 3
    ARGON2_PARALLELISM: int = 4

    # Rate limiting
    RATE_LIMIT_ANONYMOUS_RPM: int = 20
    RATE_LIMIT_AUTHENTICATED_RPM: int = 100
    RATE_LIMIT_ANALYSIS_RPM: int = 10

    MAX_CONCURRENT_SESSIONS: int = 5

    # =========================================================================
    # DATABASE - PostgreSQL
    # =========================================================================
    DATABASE_URL: str = Field(..., description="Async PostgreSQL connection string")
    SYNC_DATABASE_URL: str = Field(..., description="Sync PostgreSQL connection string for migrations")
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600

    # =========================================================================
    # GRAPH DATABASE - Neo4j
    # =========================================================================
    NEO4J_URI: str = Field(..., description="Neo4j Bolt URI")
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = Field(..., min_length=1)
    NEO4J_DATABASE: str = "neo4j"
    NEO4J_MAX_CONNECTION_LIFETIME: int = 3600
    NEO4J_MAX_CONNECTION_POOL_SIZE: int = 50

    # =========================================================================
    # CACHE & MESSAGE QUEUE - Redis
    # =========================================================================
    REDIS_URL: str = Field(..., description="Redis connection string")
    REDIS_MAX_CONNECTIONS: int = 50
    REDIS_SOCKET_TIMEOUT: int = 5
    REDIS_SOCKET_CONNECT_TIMEOUT: int = 5

    CELERY_BROKER_URL: str = Field(..., description="Celery broker URL")
    CELERY_RESULT_BACKEND: str = Field(..., description="Celery result backend URL")

    # =========================================================================
    # MLFLOW - Experiment Tracking
    # =========================================================================
    MLFLOW_TRACKING_URI: str = "http://localhost:5000"
    MLFLOW_EXPERIMENT_NAME: str = "sentinel"
    MLFLOW_ARTIFACT_ROOT: str = "./mlruns"
    MODEL_REGISTRY_URI: str = "sqlite:///./model_registry.db"

    # =========================================================================
    # THREAT INTELLIGENCE FEEDS
    # =========================================================================
    PHISHTANK_API_KEY: Optional[str] = None
    PHISHTANK_FEED_URL: str = "https://data.phishtank.com/data/online-valid.csv"
    PHISHTANK_POLL_INTERVAL_MINUTES: int = 15

    OPENPHISH_FEED_URL: str = "https://openphish.com/feed.txt"
    OPENPHISH_POLL_INTERVAL_MINUTES: int = 30

    URLHAUS_FEED_URL: str = "https://urlhaus.abuse.ch/downloads/csv/"
    URLHAUS_POLL_INTERVAL_MINUTES: int = 60

    STIX_FEEDS_CONFIG: str = "[]"
    TAXII_SERVER_URL: Optional[str] = None
    TAXII_COLLECTION_ID: Optional[str] = None
    TAXII_API_KEY: Optional[str] = None

    # =========================================================================
    # EXTERNAL ENRICHMENT APIs
    # =========================================================================
    VIRUSTOTAL_API_KEY: Optional[str] = None
    VIRUSTOTAL_BASE_URL: str = "https://www.virustotal.com/api/v3"

    ABUSEIPDB_API_KEY: Optional[str] = None
    ABUSEIPDB_BASE_URL: str = "https://api.abuseipdb.com/api/v2"

    # =========================================================================
    # URL ANALYSIS SECURITY (SSRF Protection)
    # =========================================================================
    URL_ANALYSIS_MAX_REDIRECTS: int = 5
    URL_ANALYSIS_TIMEOUT_SECONDS: int = 10
    URL_ANALYSIS_MAX_RESPONSE_SIZE_MB: int = 5
    URL_ANALYSIS_ALLOWED_SCHEMES: str = "http,https"
    URL_ANALYSIS_BLOCK_PRIVATE_IPS: bool = True
    URL_ANALYSIS_USER_AGENT: str = "SENTINEL/1.0 (+https://github.com/yourusername/SENTINEL)"

    @field_validator("URL_ANALYSIS_ALLOWED_SCHEMES")
    @classmethod
    def parse_allowed_schemes(cls, v: str) -> List[str]:
        return [s.strip() for s in v.split(",")]

    # =========================================================================
    # MESSAGE ANALYSIS
    # =========================================================================
    MESSAGE_MAX_BODY_LENGTH: int = 50000
    MESSAGE_NER_MODEL: str = "en_core_web_sm"

    # =========================================================================
    # TRANSACTION ANALYSIS
    # =========================================================================
    TRANSACTION_MIN_HISTORY_FOR_PROFILE: int = 10
    TRANSACTION_VELOCITY_WINDOWS: str = "1h,24h,7d,30d"

    @field_validator("TRANSACTION_VELOCITY_WINDOWS")
    @classmethod
    def parse_velocity_windows(cls, v: str) -> List[str]:
        return [s.strip() for s in v.split(",")]

    # =========================================================================
    # GRAPH ENGINE
    # =========================================================================
    GRAPH_MAX_NEIGHBORS: int = 100
    GRAPH_MAX_PATH_DEPTH: int = 4
    GRAPH_ANALYTICS_SCHEDULE_CRON: str = "0 2 * * *"

    # =========================================================================
    # RISK ENGINE
    # =========================================================================
    RISK_CRITICAL_THRESHOLD: float = 80.0
    RISK_HIGH_THRESHOLD: float = 60.0
    RISK_MEDIUM_THRESHOLD: float = 40.0
    RISK_LOW_THRESHOLD: float = 20.0

    RISK_WEIGHT_MODEL_PREDICTIONS: float = 0.35
    RISK_WEIGHT_THREAT_INTEL: float = 0.25
    RISK_WEIGHT_GRAPH_RELATIONSHIPS: float = 0.20
    RISK_WEIGHT_BEHAVIORAL_ANOMALIES: float = 0.15
    RISK_WEIGHT_ANALYST_FEEDBACK: float = 0.05

    # =========================================================================
    # REPORTING
    # =========================================================================
    REPORT_OUTPUT_DIR: str = "./reports"
    REPORT_TEMPLATE_DIR: str = "./templates/reports"

    # =========================================================================
    # FRONTEND
    # =========================================================================
    FRONTEND_URL: str = "http://localhost:3000"
    VITE_API_BASE_URL: str = "http://localhost:8000/api/v1"
    VITE_WS_BASE_URL: str = "ws://localhost:8000/ws"

    # =========================================================================
    # EMAIL (Optional)
    # =========================================================================
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM: str = "noreply@sentinel.local"
    SMTP_TLS: bool = True

    # =========================================================================
    # SENTRY ERROR TRACKING (Optional)
    # =========================================================================
    SENTRY_DSN: Optional[str] = None
    SENTRY_ENVIRONMENT: str = "development"
    SENTRY_TRACES_SAMPLE_RATE: float = 0.1

    # =========================================================================
    # FEATURE FLAGS
    # =========================================================================
    ENABLE_GRAPH_ANALYTICS: bool = True
    ENABLE_THREAT_INTEL_INGESTION: bool = True
    ENABLE_MODEL_MONITORING: bool = True
    ENABLE_WEBSOCKETS: bool = True
    ENABLE_MFA: bool = False

    # =========================================================================
    # COMPUTED PROPERTIES
    # =========================================================================
    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def risk_thresholds(self) -> dict:
        return {
            "critical": self.RISK_CRITICAL_THRESHOLD,
            "high": self.RISK_HIGH_THRESHOLD,
            "medium": self.RISK_MEDIUM_THRESHOLD,
            "low": self.RISK_LOW_THRESHOLD,
        }

    @property
    def risk_weights(self) -> dict:
        return {
            "model_predictions": self.RISK_WEIGHT_MODEL_PREDICTIONS,
            "threat_intel": self.RISK_WEIGHT_THREAT_INTEL,
            "graph_relationships": self.RISK_WEIGHT_GRAPH_RELATIONSHIPS,
            "behavioral_anomalies": self.RISK_WEIGHT_BEHAVIORAL_ANOMALIES,
            "analyst_feedback": self.RISK_WEIGHT_ANALYST_FEEDBACK,
        }


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()