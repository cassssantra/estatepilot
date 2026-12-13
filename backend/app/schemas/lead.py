"""Pydantic schemas for Lead resources and scoring."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


LeadIntent = Literal["buy", "rent", "sell", "unknown"]
LeadCategory = Literal["Hot", "Warm", "Cold"]
LeadStatus = Literal[
    "new",
    "contacted",
    "qualified",
    "viewing_scheduled",
    "closed_won",
    "closed_lost",
]
LeadTimeline = Literal[
    "immediate",
    "within_1_month",
    "1_3_months",
    "3_6_months",
    "6_plus_months",
    "exploring",
]


class ScoreBreakdown(BaseModel):
    """Deterministic 100-point lead scoring breakdown."""

    intent: int = 0
    budget: int = 0
    timeline: int = 0
    requirements: int = 0
    contact_consent: int = 0
    engagement: int = 0


class LeadSummary(BaseModel):
    """Compact lead representation returned in chat responses."""

    lead_id: uuid.UUID
    score: int
    category: LeadCategory
    intent: LeadIntent
    follow_up_consent: bool


class LeadResponse(BaseModel):
    """Full Lead API representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    intent: LeadIntent
    budget_min: float | None = None
    budget_max: float | None = None
    preferred_location: str | None = None
    property_type: str | None = None
    bedrooms: int | None = None
    timeline: str | None = None
    requirements: list[str] = Field(default_factory=list)
    notes: str | None = None
    score: int
    score_breakdown: ScoreBreakdown = Field(default_factory=ScoreBreakdown)
    category: LeadCategory
    follow_up_consent: bool
    status: LeadStatus
    source: str
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class LeadUpdate(BaseModel):
    """CRM partial update schema for a lead."""

    name: str | None = Field(default=None, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    intent: LeadIntent | None = None
    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)
    preferred_location: str | None = Field(default=None, max_length=150)
    property_type: str | None = Field(default=None, max_length=50)
    bedrooms: int | None = Field(default=None, ge=0, le=50)
    timeline: str | None = Field(default=None, max_length=50)
    requirements: list[str] | None = None
    notes: str | None = None
    follow_up_consent: bool | None = None
    status: LeadStatus | None = None


class LeadStatsResponse(BaseModel):
    """Aggregated lead analytics for CRM."""

    total_leads: int
    average_score: float
    by_category: dict[str, int]
    by_intent: dict[str, int]
    by_status: dict[str, int]
    consented_leads: int
    unconsented_with_contact: int
