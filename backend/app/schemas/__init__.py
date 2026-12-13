"""Pydantic schemas export."""

from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentUpdate,
    AvailableSlotResponse,
    AvailableSlotsListResponse,
)
from app.schemas.chat import ChatMessageRequest, ChatMessageResponse
from app.schemas.common import DeleteResponse, ErrorEnvelope, HealthResponse, PaginatedResponse
from app.schemas.conversation import (
    ConversationDetailResponse,
    ConversationSummaryResponse,
    MessageResponse,
)
from app.schemas.crm import DashboardOverviewResponse, LeadDetailResponse
from app.schemas.lead import LeadResponse, LeadStatsResponse, LeadSummary, LeadUpdate, ScoreBreakdown
from app.schemas.property import (
    PropertyCreate,
    PropertyResponse,
    PropertySummary,
    PropertyUpdate,
)

__all__ = [
    "AppointmentCreate",
    "AppointmentResponse",
    "AppointmentUpdate",
    "AvailableSlotResponse",
    "AvailableSlotsListResponse",
    "ChatMessageRequest",
    "ChatMessageResponse",
    "ConversationDetailResponse",
    "ConversationSummaryResponse",
    "DashboardOverviewResponse",
    "DeleteResponse",
    "ErrorEnvelope",
    "HealthResponse",
    "LeadDetailResponse",
    "LeadResponse",
    "LeadStatsResponse",
    "LeadSummary",
    "LeadUpdate",
    "MessageResponse",
    "PaginatedResponse",
    "PropertyCreate",
    "PropertyResponse",
    "PropertySummary",
    "PropertyUpdate",
    "ScoreBreakdown",
]
