"""SQLAlchemy 2.x declarative base and portable column types."""

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase


JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


class TimestampMixin:
    """Reusable created_at and updated_at columns."""

    created_at: datetime
    updated_at: datetime


def utc_datetime_column(nullable: bool = False):
    """Create timezone-aware DateTime column."""
    return DateTime(timezone=True)
