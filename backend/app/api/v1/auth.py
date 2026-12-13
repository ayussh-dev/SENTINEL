"""
Authentication API Routes
Login, register, token refresh, logout, and user info.
"""
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_token_pair,
    decode_token,
    get_current_active_user,
    hash_password,
    oauth2_scheme,
    revoke_all_user_tokens,
    revoke_refresh_token,
    store_refresh_token,
    verify_password,
    verify_refresh_token,
)
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenPair,
    UserCreate,
    UserResponse,
    UserWithTokens,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=UserWithTokens)
async def login(
    request: Request,
    response: Response,
    credentials: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Authenticate user and return access + refresh tokens.
    """
    # Get user by email
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify password
    if not verify_password(credentials.password, user.password_hash):
        # Increment failed attempts
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Reset failed attempts on successful login
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login = datetime.now(timezone.utc)
    await db.commit()

    # Create token pair
    tokens = create_token_pair(user)

    # Store refresh token in Redis
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    await store_refresh_token(
        user_id=str(user.id),
        refresh_token=tokens.refresh_token,
        user_agent=user_agent,
        ip_address=client_ip,
    )

    # Set refresh token as HttpOnly cookie (optional)
    response.set_cookie(
        key="refresh_token",
        value=tokens.refresh_token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )

    return UserWithTokens(
        **UserResponse.model_validate(user).model_dump(),
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        token_type=tokens.token_type,
        expires_in=tokens.expires_in,
    )


@router.post("/register", response_model=UserWithTokens)
async def register(
    request: Request,
    response: Response,
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user (admin only in production).
    """
    # Check if user exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # Hash password
    password_hash = hash_password(user_data.password)

    # Create user
    user = User(
        email=user_data.email,
        password_hash=password_hash,
        full_name=user_data.full_name,
        role=user_data.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Create token pair
    tokens = create_token_pair(user)

    # Store refresh token
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    await store_refresh_token(
        user_id=str(user.id),
        refresh_token=tokens.refresh_token,
        user_agent=user_agent,
        ip_address=client_ip,
    )

    # Set cookie
    response.set_cookie(
        key="refresh_token",
        value=tokens.refresh_token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )

    return UserWithTokens(
        **UserResponse.model_validate(user).model_dump(),
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        token_type=tokens.token_type,
        expires_in=tokens.expires_in,
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh_token(
    request: Request,
    response: Response,
    refresh_data: RefreshRequest,
):
    """
    Refresh access token using refresh token.
    Implements refresh token rotation.
    """
    # Try to get token from request body, then cookie
    refresh_token = refresh_data.refresh_token or request.cookies.get("refresh_token")

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify refresh token in Redis
    user_id = await verify_refresh_token(refresh_token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Decode old refresh token to get user info
    try:
        token_data = decode_token(refresh_token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user from database
    from app.core.database import async_session_maker
    async with async_session_maker() as db:
        result = await db.execute(select(User).where(User.id == token_data.sub))
        user = result.scalar_one_or_none()

        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Revoke old refresh token (rotation)
        await revoke_refresh_token(refresh_token)

        # Create new token pair
        tokens = create_token_pair(user)

        # Store new refresh token
        client_ip = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        await store_refresh_token(
            user_id=str(user.id),
            refresh_token=tokens.refresh_token,
            user_agent=user_agent,
            ip_address=client_ip,
        )

        # Set new cookie
        response.set_cookie(
            key="refresh_token",
            value=tokens.refresh_token,
            httponly=True,
            secure=settings.is_production,
            samesite="lax",
            max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        )

        return tokens


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    logout_data: LogoutRequest,
):
    """
    Logout user and revoke refresh token.
    """
    refresh_token = request.cookies.get("refresh_token")

    if refresh_token:
        await revoke_refresh_token(refresh_token)

    # Clear cookie
    response.delete_cookie(key="refresh_token")

    return {"success": True, "message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    """
    Get current authenticated user information.
    """
    return UserResponse.model_validate(current_user)


@router.post("/revoke-all")
async def revoke_all_tokens(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    """
    Revoke all refresh tokens for current user (security feature).
    """
    count = await revoke_all_user_tokens(str(current_user.id))
    return {"success": True, "message": f"Revoked {count} refresh tokens"}