"""Pydantic schemas for CRM Dashboard overview and detail views."""

from pydantic import BaseModel, Field

from app.schemas.appointment import AppointmentResponse
from app.schemas.conversation import ConversationSummaryResponse
from app.schemas.lead import LeadResponse


class CategoryCount(BaseModel):
    """Chart bucket for lead categories."""

    category: str
    count: int


class IntentCount(BaseModel):
    """Chart bucket for lead intents."""

    intent: str
    count: int


class LocalityCount(BaseModel):
    """Chart bucket for property localities."""

    locality: str
    count: int


class DashboardOverviewResponse(BaseModel):
    """CRM dashboard overview metrics and summary lists."""

    total_leads: int
    hot_leads: int
    warm_leads: int
    cold_leads: int
    average_lead_score: float
    total_properties: int
    available_properties: int
    total_conversations: int
    upcoming_appointments: int
    leads_by_category: list[CategoryCount] = Field(default_factory=list)
    leads_by_intent: list[IntentCount] = Field(default_factory=list)
    properties_by_locality: list[LocalityCount] = Field(default_factory=list)
    recent_leads: list[LeadResponse] = Field(default_factory=list)
    upcoming_appointment_list: list[AppointmentResponse] = Field(default_factory=list)
    demo_disclaimer: str = "All metrics reflect fictional Skyline Realty demo records."


class LeadDetailResponse(BaseModel):
    """Lead detail view with associated conversations and appointments."""

    lead: LeadResponse
    conversations: list[ConversationSummaryResponse] = Field(default_factory=list)
    appointments: list[AppointmentResponse] = Field(default_factory=list)
