"""
Authentication Schemas
Request/response models for authentication endpoints.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.schemas.common import IDMixin, TimestampMixin


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)


class UserCreate(UserBase):
    """User creation request."""
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field("viewer", pattern="^(admin|analyst|viewer)$")


class UserUpdate(BaseModel):
    """User update request."""
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    role: Optional[str] = Field(None, pattern="^(admin|analyst|viewer)$")
    is_active: Optional[bool] = None


class UserResponse(UserBase, IDMixin, TimestampMixin):
    """User response."""
    role: str
    is_active: bool
    mfa_enabled: bool
    last_login: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    """Login request."""
    email: EmailStr
    password: str
    remember_me: bool = False


class RefreshRequest(BaseModel):
    """Token refresh request."""
    refresh_token: str


class Token(BaseModel):
    """Token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPair(Token):
    """Token pair response."""
    refresh_token: str


class LogoutRequest(BaseModel):
    """Logout request."""
    pass  # Token in header


class UserWithTokens(UserResponse):
    """User with tokens for login/register response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int