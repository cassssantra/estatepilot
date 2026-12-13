"""Shared schemas for pagination, errors, and health checks."""

from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated envelope for list endpoints."""

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class DeleteResponse(BaseModel):
    """Standard delete confirmation response."""

    deleted: bool = True
    id: str


class ErrorDetail(BaseModel):
    """Structured error body."""

    code: str
    message: str
    details: Any = None


class ErrorEnvelope(BaseModel):
    """Standard error response envelope."""

    error: ErrorDetail


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["ok", "degraded"]
    service: str
    database: str
    demo_mode: bool = True


class PaginationParams(BaseModel):
    """Normalized pagination query values."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
