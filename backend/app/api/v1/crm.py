"""CRM API endpoints. Every route requires an admin JWT or the internal service key."""

from datetime import datetime
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_crm_access
from app.schemas.appointment import AppointmentResponse, AppointmentUpdate
from app.schemas.common import DeleteResponse, PaginatedResponse
from app.schemas.conversation import ConversationDetailResponse, ConversationSummaryResponse
from app.schemas.crm import DashboardOverviewResponse, LeadDetailResponse
from app.schemas.lead import LeadCategory, LeadIntent, LeadResponse, LeadStatsResponse, LeadStatus, LeadUpdate
from app.schemas.property import PropertyCreate, PropertyResponse, PropertyUpdate
from app.services.appointment_service import (
    delete_appointment,
    list_appointments,
    to_appointment_response,
    update_appointment,
)
from app.services.crm_service import (
    get_conversation_detail,
    get_dashboard_overview,
    get_lead_detail,
    get_lead_stats,
    list_conversations,
    list_leads,
    update_lead,
)
from app.services.property_service import (
    PropertyFilterParams,
    create_property,
    delete_property,
    get_property_or_404,
    list_properties,
    update_property,
)

router = APIRouter(prefix="/crm", tags=["CRM"], dependencies=[Depends(require_crm_access)])


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
def crm_dashboard_overview(db: Session = Depends(get_db)) -> DashboardOverviewResponse:
    """Return CRM dashboard KPIs, charts, and recent activity."""
    return get_dashboard_overview(db)


@router.get("/leads", response_model=PaginatedResponse[LeadResponse])
def crm_list_leads(
    search: str | None = Query(default=None),
    category: LeadCategory | None = Query(default=None),
    intent: LeadIntent | None = Query(default=None),
    status_filter: LeadStatus | None = Query(default=None, alias="status"),
    follow_up_consent: bool | None = Query(default=None),
    min_score: int | None = Query(default=None, ge=0, le=100),
    max_score: int | None = Query(default=None, ge=0, le=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: Literal["score", "created_at", "updated_at", "budget_max", "name"] = Query(
        default="score"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LeadResponse]:
    """List, filter, sort, and paginate CRM leads."""
    return list_leads(
        db,
        search=search,
        category=category,
        intent=intent,
        status=status_filter,
        follow_up_consent=follow_up_consent,
        min_score=min_score,
        max_score=max_score,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


# Registered before /leads/{lead_id} so "stats" is not parsed as a UUID.
@router.get("/leads/stats", response_model=LeadStatsResponse)
def crm_lead_stats(db: Session = Depends(get_db)) -> LeadStatsResponse:
    """Return aggregated lead counts, score averages, and consent metrics."""
    return get_lead_stats(db)


@router.get("/leads/{lead_id}", response_model=LeadDetailResponse)
def crm_get_lead(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> LeadDetailResponse:
    """Fetch a lead along with linked conversations and appointments."""
    return get_lead_detail(db, lead_id)


@router.patch("/leads/{lead_id}", response_model=LeadResponse)
def crm_patch_lead(
    lead_id: uuid.UUID,
    payload: LeadUpdate,
    db: Session = Depends(get_db),
) -> LeadResponse:
    """Update lead fields and deterministically recalculate lead score."""
    lead = update_lead(db, lead_id, payload)
    return LeadResponse.model_validate(lead)


@router.get("/conversations", response_model=PaginatedResponse[ConversationSummaryResponse])
def crm_list_conversations(
    search: str | None = Query(default=None),
    status_filter: Literal["active", "completed", "archived"] | None = Query(
        default=None, alias="status"
    ),
    lead_id: uuid.UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: Literal["updated_at", "created_at", "title"] = Query(default="updated_at"),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ConversationSummaryResponse]:
    """List conversations with message counts and lead qualification summaries."""
    return list_conversations(
        db,
        search=search,
        status=status_filter,
        lead_id=lead_id,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
def crm_get_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    """Fetch full ordered transcript and linked lead for a conversation."""
    return get_conversation_detail(db, conversation_id)


@router.get("/properties", response_model=PaginatedResponse[PropertyResponse])
def crm_list_properties(
    search: str | None = Query(default=None),
    city: str | None = Query(default=None),
    locality: str | None = Query(default=None),
    property_type: str | None = Query(default=None),
    listing_type: Literal["sale", "rent"] | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    bedrooms: int | None = Query(default=None, ge=0),
    bathrooms: float | None = Query(default=None, ge=0),
    min_area_sqft: int | None = Query(default=None, gt=0),
    is_featured: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: Literal["price", "created_at", "bedrooms", "area_sqft", "title"] = Query(
        default="created_at"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PropertyResponse]:
    """List all CRM properties across all statuses with filtering and pagination."""
    filters = PropertyFilterParams(
        search=search,
        city=city,
        locality=locality,
        property_type=property_type,
        listing_type=listing_type,
        status=status_filter,
        min_price=min_price,
        max_price=max_price,
        bedrooms=bedrooms,
        bathrooms=bathrooms,
        min_area_sqft=min_area_sqft,
        is_featured=is_featured,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return list_properties(db, filters, default_available_only=False)


@router.post("/properties", response_model=PropertyResponse, status_code=status.HTTP_201_CREATED)
def crm_create_property(
    payload: PropertyCreate,
    db: Session = Depends(get_db),
) -> PropertyResponse:
    """Create a new demo property listing from the CRM."""
    prop = create_property(db, payload)
    return PropertyResponse.model_validate(prop)


@router.get("/properties/{property_id}", response_model=PropertyResponse)
def crm_get_property(
    property_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> PropertyResponse:
    """Fetch a single property from CRM."""
    prop = get_property_or_404(db, property_id)
    return PropertyResponse.model_validate(prop)


@router.patch("/properties/{property_id}", response_model=PropertyResponse)
def crm_patch_property(
    property_id: uuid.UUID,
    payload: PropertyUpdate,
    db: Session = Depends(get_db),
) -> PropertyResponse:
    """Update a property listing from CRM."""
    prop = update_property(db, property_id, payload)
    return PropertyResponse.model_validate(prop)


@router.delete("/properties/{property_id}", response_model=DeleteResponse)
def crm_delete_property(
    property_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DeleteResponse:
    """Delete a property listing from CRM."""
    delete_property(db, property_id)
    return DeleteResponse(deleted=True, id=str(property_id))


@router.get("/appointments", response_model=PaginatedResponse[AppointmentResponse])
def crm_list_appointments(
    status_filter: str | None = Query(default=None, alias="status"),
    property_id: uuid.UUID | None = Query(default=None),
    lead_id: uuid.UUID | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: Literal["scheduled_start", "created_at", "status"] = Query(default="scheduled_start"),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AppointmentResponse]:
    """List appointments with filtering, sorting, and pagination."""
    return list_appointments(
        db,
        status_filter=status_filter,
        property_id=property_id,
        lead_id=lead_id,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.patch("/appointments/{appointment_id}", response_model=AppointmentResponse)
def crm_patch_appointment(
    appointment_id: uuid.UUID,
    payload: AppointmentUpdate,
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    """Update appointment status or reschedule with overlap validation."""
    appointment = update_appointment(db, appointment_id, payload)
    return to_appointment_response(appointment)


@router.delete("/appointments/{appointment_id}", response_model=DeleteResponse)
def crm_delete_appointment(
    appointment_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DeleteResponse:
    """Delete an appointment record."""
    delete_appointment(db, appointment_id)
    return DeleteResponse(deleted=True, id=str(appointment_id))
