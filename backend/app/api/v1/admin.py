"""
Admin API Routes
User management, audit logs, and system configuration.
"""
from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_admin
from app.models.user import User
from app.models.audit import AuditEvent
from app.models.system_config import SystemConfig
from app.schemas.auth import UserCreate, UserResponse, UserUpdate

router = APIRouter(prefix="/admin", tags=["Admin"])


# User Management
@router.get("/users", response_model=list[UserResponse])
async def list_users(
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    role: str | None = Query(None),
    is_active: bool | None = Query(None),
):
    """
    List all users (admin only).
    """
    query = select(User)

    if role:
        query = query.where(User.role == role)
    if is_active is not None:
        query = query.where(User.is_active == is_active)

    query = query.order_by(User.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    users = result.scalars().all()

    return [UserResponse.model_validate(u) for u in users]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new user (admin only).
    """
    # Check if user exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    from app.core.security import hash_password
    user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        full_name=user_data.full_name,
        role=user_data.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return UserResponse.model_validate(user)


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
):
    """
    Get a user by ID (admin only).
    """
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserResponse.model_validate(user)


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
):
    """
    Update a user (admin only).
    """
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = user_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)

    await db.commit()
    await db.refresh(user)

    return UserResponse.model_validate(user)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a user (admin only).
    """
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")

    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    await db.delete(user)
    await db.commit()


# Audit Logs
@router.get("/audit-logs")
async def list_audit_logs(
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user_id: UUID | None = Query(None),
    action: str | None = Query(None),
    resource_type: str | None = Query(None),
    resource_id: UUID | None = Query(None),
):
    """
    List audit logs (admin only).
    """
    query = select(AuditEvent)

    if user_id:
        query = query.where(AuditEvent.user_id == user_id)
    if action:
        query = query.where(AuditEvent.action == action)
    if resource_type:
        query = query.where(AuditEvent.resource_type == resource_type)
    if resource_id:
        query = query.where(AuditEvent.resource_id == resource_id)

    query = query.order_by(AuditEvent.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    logs = result.scalars().all()

    return [
        {
            "id": str(log.id),
            "user_id": str(log.user_id) if log.user_id else None,
            "action": log.action.value,
            "resource_type": log.resource_type,
            "resource_id": str(log.resource_id) if log.resource_id else None,
            "old_values": log.old_values,
            "new_values": log.new_values,
            "ip_address": log.ip_address,
            "request_id": str(log.request_id) if log.request_id else None,
            "success": log.success,
            "error_message": log.error_message,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


# System Configuration
@router.get("/config")
async def list_config(
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
):
    """
    List all system configuration (admin only).
    """
    result = await db.execute(select(SystemConfig))
    configs = result.scalars().all()

    return [
        {
            "key": cfg.key,
            "value": cfg.value,
            "description": cfg.description,
            "is_sensitive": cfg.is_sensitive,
            "updated_by": str(cfg.updated_by) if cfg.updated_by else None,
            "updated_at": cfg.updated_at.isoformat(),
        }
        for cfg in configs
    ]


@router.get("/config/{key}")
async def get_config(
    key: str,
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
):
    """
    Get a system configuration value (admin only).
    """
    cfg = await db.get(SystemConfig, key)
    if not cfg:
        raise HTTPException(status_code=404, detail="Configuration not found")

    return {
        "key": cfg.key,
        "value": cfg.value,
        "description": cfg.description,
        "is_sensitive": cfg.is_sensitive,
        "updated_by": str(cfg.updated_by) if cfg.updated_by else None,
        "updated_at": cfg.updated_at.isoformat(),
    }


@router.patch("/config/{key}")
async def update_config(
    key: str,
    value: dict,
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
):
    """
    Update a system configuration value (admin only).
    """
    cfg = await db.get(SystemConfig, key)
    if not cfg:
        raise HTTPException(status_code=404, detail="Configuration not found")

    cfg.value = value
    cfg.updated_by = current_user.id
    cfg.updated_at = datetime.now(timezone.utc)

    await db.commit()

    return {
        "key": cfg.key,
        "value": cfg.value,
        "description": cfg.description,
        "is_sensitive": cfg.is_sensitive,
        "updated_by": str(cfg.updated_by) if cfg.updated_by else None,
        "updated_at": cfg.updated_at.isoformat(),
    }