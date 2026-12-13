"""
Common Schemas
Shared schemas for pagination, responses, and errors.
"""
from typing import Any, Generic, Optional, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PaginationParams(BaseModel):
    """Pagination query parameters."""
    page: int = Field(1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")
    sort: Optional[str] = Field(None, description="Sort field (prefix with - for desc)")

    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(BaseModel, Generic[TypeVar("T")]):
    """Paginated response wrapper."""
    data: list[TypeVar("T")]
    pagination: dict
    meta: dict

    model_config = ConfigDict(from_attributes=True)


class ErrorDetail(BaseModel):
    """Error detail structure."""
    code: str
    message: str
    details: Optional[dict] = None


class ErrorResponse(BaseModel):
    """Standard error response."""
    success: bool = False
    error: ErrorDetail
    meta: dict

    model_config = ConfigDict(from_attributes=True)


class SuccessResponse(BaseModel, Generic[TypeVar("T")]):
    """Standard success response."""
    success: bool = True
    data: TypeVar("T")
    meta: dict

    model_config = ConfigDict(from_attributes=True)


class BaseSchema(BaseModel):
    """Base schema with common configuration."""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        use_enum_values=True,
        str_strip_whitespace=True,
    )


class TimestampMixin(BaseModel):
    """Mixin for created_at/updated_at timestamps."""
    created_at: str  # ISO format datetime
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class IDMixin(BaseModel):
    """Mixin for UUID id field."""
    id: UUID

    model_config = ConfigDict(from_attributes=True)


# Type variables for generic responses
T = TypeVar("T")