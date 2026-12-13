"""Pydantic schemas for Conversation and Message resources."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.lead import LeadResponse


MessageRole = Literal["user", "assistant", "system"]
ConversationStatus = Literal["active", "completed", "archived"]


class MessageResponse(BaseModel):
    """Serialized conversation message turn."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: MessageRole
    content: str
    recommended_property_ids: list[str] = Field(default_factory=list)
    timestamp: datetime = Field(validation_alias="created_at")


class ConversationSummaryResponse(BaseModel):
    """Conversation list item for CRM."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    lead_id: uuid.UUID | None = None
    title: str | None = None
    channel: str
    status: ConversationStatus
    extracted_fields: dict[str, Any] = Field(default_factory=dict)
    message_count: int = 0
    last_message_preview: str | None = None
    lead_name: str | None = None
    lead_category: str | None = None
    lead_score: int | None = None
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class ConversationDetailResponse(BaseModel):
    """Full conversation transcript and linked lead."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    lead_id: uuid.UUID | None = None
    title: str | None = None
    channel: str
    status: ConversationStatus
    extracted_fields: dict[str, Any] = Field(default_factory=dict)
    lead: LeadResponse | None = None
    messages: list[MessageResponse] = Field(default_factory=list)
    is_demo: bool
    created_at: datetime
    updated_at: datetime
