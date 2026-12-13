"""Pydantic schemas for Customer Chat API."""

import uuid

from pydantic import BaseModel, Field

from app.schemas.appointment import AppointmentResponse, AvailableSlotResponse
from app.schemas.lead import LeadSummary
from app.schemas.property import PropertySummary


class ChatMessageRequest(BaseModel):
    """Customer chat request matching shared integration contract."""

    conversation_id: uuid.UUID | None = None
    message: str = Field(..., min_length=1, max_length=4000)


class ChatMessageResponse(BaseModel):
    """Customer chat response matching shared integration contract."""

    conversation_id: uuid.UUID
    assistant_message: str
    recommendations: list[PropertySummary] = Field(default_factory=list)
    lead: LeadSummary
    appointment: AppointmentResponse | None = None
    available_slots: list[AvailableSlotResponse] = Field(default_factory=list)
