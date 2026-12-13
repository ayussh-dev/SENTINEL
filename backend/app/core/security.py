"""
Security Utilities
JWT authentication, password hashing (Argon2id), and token management.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User


# =============================================================================
# Password Hashing (Argon2id)
# =============================================================================

# Argon2id hasher with configured parameters
ph = PasswordHasher(
    time_cost=settings.ARGON2_TIME_COST,
    memory_cost=settings.ARGON2_MEMORY_COST,
    parallelism=settings.ARGON2_PARALLELISM,
    hash_len=32,
    salt_len=16,
)


def hash_password(password: str) -> str:
    """Hash a password using Argon2id."""
    return ph.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its Argon2id hash."""
    try:
        ph.verify(hashed_password, plain_password)
        return True
    except VerifyMismatchError:
        return False
    except Exception:
        # Handle other argon2 exceptions (e.g., invalid hash format)
        return False


def needs_rehash(hashed_password: str) -> bool:
    """Check if password hash needs updating (parameters changed)."""
    return ph.check_needs_rehash(hashed_password)


# =============================================================================
# JWT Token Management
# =============================================================================

class TokenData(BaseModel):
    """Decoded JWT token data."""
    sub: str  # user_id
    email: str
    role: str
    type: str  # "access" or "refresh"
    jti: str  # JWT ID for revocation
    exp: int
    iat: int


class TokenPair(BaseModel):
    """Access and refresh token pair."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


def create_token(
    subject: str,
    email: str,
    role: str,
    token_type: str,
    expires_delta: timedelta,
) -> str:
    """Create a JWT token."""
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    jti = str(uuid4())

    payload = {
        "sub": subject,
        "email": email,
        "role": role,
        "type": token_type,
        "jti": jti,
        "exp": int(expire.timestamp()),
        "iat": int(now.timestamp()),
    }

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(
    user_id: str,
    email: str,
    role: str,
) -> str:
    """Create a short-lived access token."""
    return create_token(
        subject=user_id,
        email=email,
        role=role,
        token_type="access",
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(
    user_id: str,
    email: str,
    role: str,
) -> str:
    """Create a long-lived refresh token."""
    return create_token(
        subject=user_id,
        email=email,
        role=role,
        token_type="refresh",
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def create_token_pair(user: User) -> TokenPair:
    """Create access and refresh token pair for a user."""
    access_token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role.value,
    )
    refresh_token = create_refresh_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role.value,
    )

    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def decode_token(token: str) -> TokenData:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        return TokenData(**payload)
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


# =============================================================================
# OAuth2 Scheme
# =============================================================================

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login",
    scheme_name="JWT",
    auto_error=False,
)


# =============================================================================
# Refresh Token Storage (Redis)
# =============================================================================

async def store_refresh_token(
    user_id: str,
    refresh_token: str,
    user_agent: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> None:
    """Store refresh token hash in Redis with expiry."""
    import hashlib
    import redis.asyncio as redis

    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
    key = f"refresh_token:{token_hash}"

    client = redis.from_url(settings.CELERY_BROKER_URL)
    try:
        await client.hset(
            key,
            mapping={
                "user_id": user_id,
                "user_agent": user_agent or "",
                "ip_address": ip_address or "",
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        await client.expire(key, settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400)
    finally:
        await client.close()


async def verify_refresh_token(refresh_token: str) -> Optional[str]:
    """Verify refresh token exists and return user_id."""
    import hashlib
    import redis.asyncio as redis

    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
    key = f"refresh_token:{token_hash}"

    client = redis.from_url(settings.CELERY_BROKER_URL)
    try:
        user_id = await client.hget(key, "user_id")
        return user_id
    finally:
        await client.close()


async def revoke_refresh_token(refresh_token: str) -> bool:
    """Revoke a refresh token."""
    import hashlib
    import redis.asyncio as redis

    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
    key = f"refresh_token:{token_hash}"

    client = redis.from_url(settings.CELERY_BROKER_URL)
    try:
        result = await client.delete(key)
        return result > 0
    finally:
        await client.close()


async def revoke_all_user_tokens(user_id: str) -> int:
    """Revoke all refresh tokens for a user."""
    import redis.asyncio as redis

    client = redis.from_url(settings.CELERY_BROKER_URL)
    try:
        pattern = "refresh_token:*"
        count = 0
        async for key in client.scan_iter(match=pattern):
            stored_user_id = await client.hget(key, "user_id")
            if stored_user_id == user_id:
                await client.delete(key)
                count += 1
        return count
    finally:
        await client.close()


# =============================================================================
# Authentication Dependencies
# =============================================================================

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get current authenticated user from JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not token:
        raise credentials_exception

    try:
        token_data = decode_token(token)

        # Must be access token
        if token_data.type != "access":
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    # Get user from database
    result = await db.execute(select(User).where(User.id == token_data.sub))
    user = result.scalar_one_or_none()

    if not user:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Get current active user (alias for clarity)."""
    return current_user


# =============================================================================
# Role-Based Access Control
# =============================================================================

class RoleChecker:
    """Dependency for role-based access control."""

    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role.value not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {', '.join(self.allowed_roles)}",
            )
        return current_user


# Pre-defined role checkers
require_admin = RoleChecker(["admin"])
require_analyst = RoleChecker(["admin", "analyst"])
require_viewer = RoleChecker(["admin", "analyst", "viewer"])


# =============================================================================
# Permission Utilities
# =============================================================================

class Permissions:
    """Permission constants for fine-grained access control."""

    # User management
    USER_CREATE = "user:create"
    USER_READ = "user:read"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    USER_LIST = "user:list"

    # Case management
    CASE_CREATE = "case:create"
    CASE_READ = "case:read"
    CASE_UPDATE = "case:update"
    CASE_DELETE = "case:delete"
    CASE_LIST = "case:list"
    CASE_ASSIGN = "case:assign"
    CASE_CLOSE = "case:close"

    # Evidence
    EVIDENCE_CREATE = "evidence:create"
    EVIDENCE_READ = "evidence:read"
    EVIDENCE_DELETE = "evidence:delete"

    # Analysis
    ANALYSIS_SUBMIT = "analysis:submit"
    ANALYSIS_READ = "analysis:read"

    # Graph
    GRAPH_READ = "graph:read"
    GRAPH_EXPLORE = "graph:explore"

    # Threat Intelligence
    THREAT_INTEL_READ = "threat_intel:read"
    THREAT_INTEL_WRITE = "threat_intel:write"
    THREAT_INTEL_INGEST = "threat_intel:ingest"

    # Models
    MODEL_READ = "model:read"
    MODEL_PROMOTE = "model:promote"
    MODEL_ROLLBACK = "model:rollback"

    # Admin
    ADMIN_USERS = "admin:users"
    ADMIN_AUDIT = "admin:audit"
    ADMIN_CONFIG = "admin:config"
    ADMIN_SYSTEM = "admin:system"

    # Reports
    REPORT_GENERATE = "report:generate"
    REPORT_DOWNLOAD = "report:download"


# Role to permissions mapping
ROLE_PERMISSIONS: Dict[str, list[str]] = {
    "admin": [
        Permissions.USER_CREATE, Permissions.USER_READ, Permissions.USER_UPDATE,
        Permissions.USER_DELETE, Permissions.USER_LIST,
        Permissions.CASE_CREATE, Permissions.CASE_READ, Permissions.CASE_UPDATE,
        Permissions.CASE_DELETE, Permissions.CASE_LIST, Permissions.CASE_ASSIGN,
        Permissions.CASE_CLOSE,
        Permissions.EVIDENCE_CREATE, Permissions.EVIDENCE_READ, Permissions.EVIDENCE_DELETE,
        Permissions.ANALYSIS_SUBMIT, Permissions.ANALYSIS_READ,
        Permissions.GRAPH_READ, Permissions.GRAPH_EXPLORE,
        Permissions.THREAT_INTEL_READ, Permissions.THREAT_INTEL_WRITE, Permissions.THREAT_INTEL_INGEST,
        Permissions.MODEL_READ, Permissions.MODEL_PROMOTE, Permissions.MODEL_ROLLBACK,
        Permissions.ADMIN_USERS, Permissions.ADMIN_AUDIT, Permissions.ADMIN_CONFIG, Permissions.ADMIN_SYSTEM,
        Permissions.REPORT_GENERATE, Permissions.REPORT_DOWNLOAD,
    ],
    "analyst": [
        Permissions.USER_READ,
        Permissions.CASE_CREATE, Permissions.CASE_READ, Permissions.CASE_UPDATE,
        Permissions.CASE_LIST, Permissions.CASE_ASSIGN, Permissions.CASE_CLOSE,
        Permissions.EVIDENCE_CREATE, Permissions.EVIDENCE_READ,
        Permissions.ANALYSIS_SUBMIT, Permissions.ANALYSIS_READ,
        Permissions.GRAPH_READ, Permissions.GRAPH_EXPLORE,
        Permissions.THREAT_INTEL_READ, Permissions.THREAT_INTEL_WRITE,
        Permissions.MODEL_READ,
        Permissions.REPORT_GENERATE, Permissions.REPORT_DOWNLOAD,
    ],
    "viewer": [
        Permissions.USER_READ,
        Permissions.CASE_READ, Permissions.CASE_LIST,
        Permissions.EVIDENCE_READ,
        Permissions.ANALYSIS_READ,
        Permissions.GRAPH_READ,
        Permissions.THREAT_INTEL_READ,
        Permissions.MODEL_READ,
        Permissions.REPORT_DOWNLOAD,
    ],
}


def has_permission(user: User, permission: str) -> bool:
    """Check if user has a specific permission."""
    role_perms = ROLE_PERMISSIONS.get(user.role.value, [])
    return permission in role_perms


def require_permission(permission: str):
    """Dependency factory for permission-based access control."""
    async def permission_checker(current_user: User = Depends(get_current_active_user)) -> User:
        if not has_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission required: {permission}",
            )
        return current_user
    return permission_checker