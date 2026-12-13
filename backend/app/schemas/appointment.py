"""Pydantic schemas for Appointment slots and bookings."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


AppointmentStatus = Literal["pending", "confirmed", "completed", "cancelled", "rescheduled"]


class AvailableSlotResponse(BaseModel):
    """Single bookable viewing slot."""

    scheduled_start: datetime
    scheduled_end: datetime
    display_label: str
    available: bool = True


class AvailableSlotsListResponse(BaseModel):
    """List of available viewing slots returned by backend."""

    timezone: str
    property_id: uuid.UUID | None = None
    slots: list[AvailableSlotResponse]


class AppointmentCreate(BaseModel):
    """Request payload for booking a viewing appointment."""

    property_id: uuid.UUID | None = None
    lead_id: uuid.UUID | None = None
    conversation_id: uuid.UUID | None = None
    scheduled_start: datetime
    scheduled_end: datetime | None = None
    visitor_name: str | None = Field(default=None, max_length=150)
    visitor_email: EmailStr | None = None
    visitor_phone: str | None = Field(default=None, max_length=40)
    follow_up_consent: bool = False
    notes: str | None = None

    @model_validator(mode="after")
    def validate_time_window(self) -> "AppointmentCreate":
        """Ensure scheduled_end is strictly after scheduled_start when supplied."""
        if self.scheduled_end is not None and self.scheduled_end <= self.scheduled_start:
            raise ValueError("scheduled_end must be after scheduled_start.")
        return self


class AppointmentUpdate(BaseModel):
    """CRM partial update for appointment status or rescheduling."""

    property_id: uuid.UUID | None = None
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    visitor_name: str | None = Field(default=None, max_length=150)
    visitor_email: EmailStr | None = None
    visitor_phone: str | None = Field(default=None, max_length=40)
    notes: str | None = None
    status: AppointmentStatus | None = None

    @model_validator(mode="after")
    def validate_time_window(self) -> "AppointmentUpdate":
        """Validate time ordering if both bounds are provided."""
        if (
            self.scheduled_start is not None
            and self.scheduled_end is not None
            and self.scheduled_end <= self.scheduled_start
        ):
            raise ValueError("scheduled_end must be after scheduled_start.")
        return self


class AppointmentResponse(BaseModel):
    """Serialized appointment record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    lead_id: uuid.UUID | None = None
    conversation_id: uuid.UUID | None = None
    property_id: uuid.UUID | None = None
    property_title: str | None = None
    scheduled_start: datetime
    scheduled_end: datetime
    visitor_name: str | None = None
    visitor_email: str | None = None
    visitor_phone: str | None = None
    notes: str | None = None
    status: AppointmentStatus
    is_demo: bool
    created_at: datetime
    updated_at: datetime
