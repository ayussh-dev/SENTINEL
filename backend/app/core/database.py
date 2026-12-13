"""
Database Configuration and Connection Management
Handles PostgreSQL (async) and Neo4j connections.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from neo4j import AsyncGraphDatabase, AsyncDriver, AsyncSession
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import settings


# =============================================================================
# SQLAlchemy Base
# =============================================================================

class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


# =============================================================================
# PostgreSQL Async Engine & Session
# =============================================================================

# Create async engine
engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
    pool_recycle=settings.DATABASE_POOL_RECYCLE,
    pool_pre_ping=True,
    # Use NullPool for testing to avoid connection issues
    poolclass=NullPool if settings.ENVIRONMENT == "testing" else None,
)

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database sessions.
    Yields a session and ensures it's closed after use.
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Initialize database - create tables if they don't exist."""
    # Import all models to register them
    from app.models import user, case, evidence, analysis, threat_intel, model_registry, audit  # noqa: F401

    async with engine.begin() as conn:
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Close database connections."""
    await engine.dispose()


# =============================================================================
# Neo4j Async Driver & Session
# =============================================================================

neo4j_driver: Optional[AsyncDriver] = None


async def get_neo4j_driver() -> AsyncDriver:
    """Get or create Neo4j async driver."""
    global neo4j_driver
    if neo4j_driver is None:
        neo4j_driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
            max_connection_lifetime=settings.NEO4J_MAX_CONNECTION_LIFETIME,
            max_connection_pool_size=settings.NEO4J_MAX_CONNECTION_POOL_SIZE,
        )
        # Verify connectivity
        await neo4j_driver.verify_connectivity()
    return neo4j_driver


async def get_neo4j_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for Neo4j sessions.
    Yields a session and ensures it's closed after use.
    """
    driver = await get_neo4j_driver()
    async with driver.session(database=settings.NEO4J_DATABASE) as session:
        try:
            yield session
        finally:
            await session.close()


async def init_neo4j() -> None:
    """Initialize Neo4j - create constraints and indexes."""
    driver = await get_neo4j_driver()
    async with driver.session(database=settings.NEO4J_DATABASE) as session:
        # Constraints (unique)
        constraints = [
            "CREATE CONSTRAINT email_message_id IF NOT EXISTS FOR (e:Email) REQUIRE e.message_id IS UNIQUE",
            "CREATE CONSTRAINT url_normalized IF NOT EXISTS FOR (u:URL) REQUIRE u.normalized_url IS UNIQUE",
            "CREATE CONSTRAINT domain_fqdn IF NOT EXISTS FOR (d:Domain) REQUIRE d.fqdn IS UNIQUE",
            "CREATE CONSTRAINT ip_address IF NOT EXISTS FOR (ip:IPAddress) REQUIRE ip.address IS UNIQUE",
            "CREATE CONSTRAINT filehash_value IF NOT EXISTS FOR (f:FileHash) REQUIRE f.hash_value IS UNIQUE",
            "CREATE CONSTRAINT account_id IF NOT EXISTS FOR (a:Account) REQUIRE a.account_id IS UNIQUE",
            "CREATE CONSTRAINT txn_id IF NOT EXISTS FOR (t:Transaction) REQUIRE t.txn_id IS UNIQUE",
            "CREATE CONSTRAINT indicator_stix_id IF NOT EXISTS FOR (i:Indicator) REQUIRE i.stix_id IS UNIQUE",
            "CREATE CONSTRAINT case_number IF NOT EXISTS FOR (c:Case) REQUIRE c.case_number IS UNIQUE",
            "CREATE CONSTRAINT malware_name IF NOT EXISTS FOR (m:Malware) REQUIRE m.name IS UNIQUE",
            "CREATE CONSTRAINT actor_name IF NOT EXISTS FOR (a:ThreatActor) REQUIRE a.name IS UNIQUE",
            "CREATE CONSTRAINT campaign_name IF NOT EXISTS FOR (c:Campaign) REQUIRE c.name IS UNIQUE",
        ]

        for constraint in constraints:
            try:
                await session.run(constraint)
            except Exception as e:
                # Constraint might already exist
                pass

        # Indexes
        indexes = [
            "CREATE INDEX email_from_addr IF NOT EXISTS FOR (e:Email) ON (e.from_addr)",
            "CREATE INDEX email_date IF NOT EXISTS FOR (e:Email) ON (e.date)",
            "CREATE INDEX url_domain IF NOT EXISTS FOR (u:URL) ON (u.domain)",
            "CREATE INDEX url_risk_score IF NOT EXISTS FOR (u:URL) ON (u.risk_score)",
            "CREATE INDEX domain_registrable IF NOT EXISTS FOR (d:Domain) ON (d.registrable_domain)",
            "CREATE INDEX domain_tld IF NOT EXISTS FOR (d:Domain) ON (d.tld)",
            "CREATE INDEX ip_asn IF NOT EXISTS FOR (ip:IPAddress) ON (ip.asn)",
            "CREATE INDEX ip_country IF NOT EXISTS FOR (ip:IPAddress) ON (ip.country)",
            "CREATE INDEX txn_timestamp IF NOT EXISTS FOR (t:Transaction) ON (t.timestamp)",
            "CREATE INDEX indicator_type IF NOT EXISTS FOR (i:Indicator) ON (i.indicator_type)",
            "CREATE INDEX indicator_value IF NOT EXISTS FOR (i:Indicator) ON (i.value)",
            "CREATE INDEX indicator_source IF NOT EXISTS FOR (i:Indicator) ON (i.source)",
            "CREATE INDEX case_status IF NOT EXISTS FOR (c:Case) ON (c.status)",
            "CREATE INDEX case_created IF NOT EXISTS FOR (c:Case) ON (c.created_at)",
        ]

        for index in indexes:
            try:
                await session.run(index)
            except Exception:
                pass


async def close_neo4j() -> None:
    """Close Neo4j driver."""
    global neo4j_driver
    if neo4j_driver:
        await neo4j_driver.close()
        neo4j_driver = None


# =============================================================================
# Health Checks
# =============================================================================

async def check_postgres() -> bool:
    """Check PostgreSQL connectivity."""
    try:
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        return True
    except Exception:
        return False


async def check_neo4j() -> bool:
    """Check Neo4j connectivity."""
    try:
        driver = await get_neo4j_driver()
        await driver.verify_connectivity()
        return True
    except Exception:
        return False


async def check_redis() -> bool:
    """Check Redis connectivity."""
    try:
        import redis.asyncio as redis
        client = redis.from_url(settings.REDIS_URL)
        await client.ping()
        await client.close()
        return True
    except Exception:
        return False