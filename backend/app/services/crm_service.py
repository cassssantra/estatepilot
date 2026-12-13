"""CRM dashboard, lead management, and conversation analytics services."""

import math
import uuid

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import NotFoundError
from app.db.base import utcnow
from app.models.appointment import Appointment
from app.models.conversation import Conversation
from app.models.lead import Lead
from app.models.message import Message
from app.models.property import Property
from app.schemas.common import PaginatedResponse
from app.schemas.conversation import (
    ConversationDetailResponse,
    ConversationSummaryResponse,
    MessageResponse,
)
from app.schemas.crm import (
    CategoryCount,
    DashboardOverviewResponse,
    IntentCount,
    LeadDetailResponse,
    LocalityCount,
)
from app.schemas.lead import LeadResponse, LeadStatsResponse, LeadUpdate
from app.services.appointment_service import ACTIVE_APPOINTMENT_STATUSES, to_appointment_response
from app.services.lead_scoring import apply_lead_score


SORTABLE_LEAD_COLUMNS = {
    "score": Lead.score,
    "created_at": Lead.created_at,
    "updated_at": Lead.updated_at,
    "budget_max": Lead.budget_max,
    "name": Lead.name,
}


def get_dashboard_overview(db: Session) -> DashboardOverviewResponse:
    """Compute CRM overview KPIs and recent activity from PostgreSQL records."""
    total_leads = db.scalar(select(func.count(Lead.id))) or 0
    hot_leads = db.scalar(select(func.count(Lead.id)).where(Lead.category == "Hot")) or 0
    warm_leads = db.scalar(select(func.count(Lead.id)).where(Lead.category == "Warm")) or 0
    cold_leads = db.scalar(select(func.count(Lead.id)).where(Lead.category == "Cold")) or 0
    avg_score = db.scalar(select(func.avg(Lead.score)))
    average_lead_score = round(float(avg_score), 1) if avg_score is not None else 0.0

    total_properties = db.scalar(select(func.count(Property.id))) or 0
    available_properties = (
        db.scalar(select(func.count(Property.id)).where(Property.status == "available")) or 0
    )
    total_conversations = db.scalar(select(func.count(Conversation.id))) or 0
    upcoming_appointments = (
        db.scalar(
            select(func.count(Appointment.id)).where(
                Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
                Appointment.scheduled_start >= utcnow(),
            )
        )
        or 0
    )

    intent_rows = db.execute(select(Lead.intent, func.count(Lead.id)).group_by(Lead.intent)).all()
    locality_rows = db.execute(
        select(Property.locality, func.count(Property.id)).group_by(Property.locality)
    ).all()

    recent_leads = db.scalars(
        select(Lead).order_by(desc(Lead.updated_at), desc(Lead.score)).limit(5)
    ).all()

    upcoming_appt_rows = db.scalars(
        select(Appointment)
        .options(joinedload(Appointment.property))
        .where(
            Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
            Appointment.scheduled_start >= utcnow(),
        )
        .order_by(asc(Appointment.scheduled_start))
        .limit(5)
    ).all()

    return DashboardOverviewResponse(
        total_leads=total_leads,
        hot_leads=hot_leads,
        warm_leads=warm_leads,
        cold_leads=cold_leads,
        average_lead_score=average_lead_score,
        total_properties=total_properties,
        available_properties=available_properties,
        total_conversations=total_conversations,
        upcoming_appointments=upcoming_appointments,
        leads_by_category=[
            CategoryCount(category="Hot", count=hot_leads),
            CategoryCount(category="Warm", count=warm_leads),
            CategoryCount(category="Cold", count=cold_leads),
        ],
        leads_by_intent=[IntentCount(intent=row[0], count=row[1]) for row in intent_rows],
        properties_by_locality=[
            LocalityCount(locality=row[0], count=row[1]) for row in locality_rows
        ],
        recent_leads=[LeadResponse.model_validate(lead) for lead in recent_leads],
        upcoming_appointment_list=[to_appointment_response(a) for a in upcoming_appt_rows],
    )


def list_leads(
    db: Session,
    *,
    search: str | None = None,
    category: str | None = None,
    intent: str | None = None,
    status: str | None = None,
    follow_up_consent: bool | None = None,
    min_score: int | None = None,
    max_score: int | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "score",
    sort_order: str = "desc",
) -> PaginatedResponse[LeadResponse]:
    """Filter, sort, and paginate CRM leads."""
    stmt = select(Lead)

    if category:
        stmt = stmt.where(Lead.category == category)
    if intent:
        stmt = stmt.where(Lead.intent == intent)
    if status:
        stmt = stmt.where(Lead.status == status)
    if follow_up_consent is not None:
        stmt = stmt.where(Lead.follow_up_consent.is_(follow_up_consent))
    if min_score is not None:
        stmt = stmt.where(Lead.score >= min_score)
    if max_score is not None:
        stmt = stmt.where(Lead.score <= max_score)
    if search:
        q = search.strip().lower()
        stmt = stmt.where(
            or_(
                func.lower(func.coalesce(Lead.name, "")).contains(q),
                func.lower(func.coalesce(Lead.email, "")).contains(q),
                func.lower(func.coalesce(Lead.preferred_location, "")).contains(q),
                func.lower(func.coalesce(Lead.notes, "")).contains(q),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    sort_col = SORTABLE_LEAD_COLUMNS.get(sort_by, Lead.score)
    order_fn = asc if sort_order.lower() == "asc" else desc
    rows = db.scalars(
        stmt.order_by(order_fn(sort_col), desc(Lead.updated_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return PaginatedResponse[LeadResponse](
        items=[LeadResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_lead_stats(db: Session) -> LeadStatsResponse:
    """Return aggregated lead distribution stats."""
    total_leads = db.scalar(select(func.count(Lead.id))) or 0
    avg_score = db.scalar(select(func.avg(Lead.score)))

    cat_rows = db.execute(select(Lead.category, func.count(Lead.id)).group_by(Lead.category)).all()
    intent_rows = db.execute(select(Lead.intent, func.count(Lead.id)).group_by(Lead.intent)).all()
    status_rows = db.execute(select(Lead.status, func.count(Lead.id)).group_by(Lead.status)).all()

    consented = (
        db.scalar(select(func.count(Lead.id)).where(Lead.follow_up_consent.is_(True))) or 0
    )
    unconsented_with_contact = (
        db.scalar(
            select(func.count(Lead.id)).where(
                Lead.follow_up_consent.is_(False),
                or_(Lead.email.is_not(None), Lead.phone.is_not(None)),
            )
        )
        or 0
    )

    by_category = {"Hot": 0, "Warm": 0, "Cold": 0}
    for cat, count in cat_rows:
        by_category[cat] = count

    return LeadStatsResponse(
        total_leads=total_leads,
        average_score=round(float(avg_score), 1) if avg_score is not None else 0.0,
        by_category=by_category,
        by_intent={intent: count for intent, count in intent_rows},
        by_status={status: count for status, count in status_rows},
        consented_leads=consented,
        unconsented_with_contact=unconsented_with_contact,
    )


def _conversation_to_summary(conv: Conversation) -> ConversationSummaryResponse:
    msgs = conv.messages or []
    last_msg = msgs[-1].content if msgs else None
    preview = (last_msg[:117] + "...") if last_msg and len(last_msg) > 120 else last_msg
    return ConversationSummaryResponse(
        id=conv.id,
        lead_id=conv.lead_id,
        title=conv.title,
        channel=conv.channel,
        status=conv.status,  # type: ignore[arg-type]
        extracted_fields=conv.extracted_fields or {},
        message_count=len(msgs),
        last_message_preview=preview,
        lead_name=conv.lead.name if conv.lead else None,
        lead_category=conv.lead.category if conv.lead else None,
        lead_score=conv.lead.score if conv.lead else None,
        is_demo=conv.is_demo,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
    )


def get_lead_detail(db: Session, lead_id: uuid.UUID) -> LeadDetailResponse:
    """Fetch a lead along with linked conversations and appointments."""
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise NotFoundError("Lead", lead_id)

    conversations = db.scalars(
        select(Conversation)
        .options(joinedload(Conversation.messages), joinedload(Conversation.lead))
        .where(Conversation.lead_id == lead.id)
        .order_by(desc(Conversation.updated_at))
    ).unique().all()

    appointments = db.scalars(
        select(Appointment)
        .options(joinedload(Appointment.property))
        .where(Appointment.lead_id == lead.id)
        .order_by(desc(Appointment.scheduled_start))
    ).all()

    return LeadDetailResponse(
        lead=LeadResponse.model_validate(lead),
        conversations=[_conversation_to_summary(c) for c in conversations],
        appointments=[to_appointment_response(a) for a in appointments],
    )


def update_lead(db: Session, lead_id: uuid.UUID, payload: LeadUpdate) -> Lead:
    """Update lead attributes and recompute deterministic lead score."""
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise NotFoundError("Lead", lead_id)

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if field == "email" and value is not None:
            setattr(lead, field, str(value))
        else:
            setattr(lead, field, value)

    user_msg_count = (
        db.scalar(
            select(func.count(Message.id))
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(Conversation.lead_id == lead.id, Message.role == "user")
        )
        or 0
    )
    has_appt = (
        db.scalar(
            select(func.count(Appointment.id)).where(
                Appointment.lead_id == lead.id,
                Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
            )
        )
        or 0
    ) > 0

    apply_lead_score(lead, user_message_count=user_msg_count, has_appointment=has_appt)
    db.commit()
    db.refresh(lead)
    return lead


def list_conversations(
    db: Session,
    *,
    search: str | None = None,
    status: str | None = None,
    lead_id: uuid.UUID | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "updated_at",
    sort_order: str = "desc",
) -> PaginatedResponse[ConversationSummaryResponse]:
    """List CRM conversations with filtering and pagination."""
    stmt = select(Conversation).options(
        joinedload(Conversation.messages), joinedload(Conversation.lead)
    )
    count_base = select(Conversation.id)

    if status:
        stmt = stmt.where(Conversation.status == status)
        count_base = count_base.where(Conversation.status == status)
    if lead_id is not None:
        stmt = stmt.where(Conversation.lead_id == lead_id)
        count_base = count_base.where(Conversation.lead_id == lead_id)
    if search:
        q = search.strip().lower()
        cond = func.lower(func.coalesce(Conversation.title, "")).contains(q)
        stmt = stmt.where(cond)
        count_base = count_base.where(cond)

    total = db.scalar(select(func.count()).select_from(count_base.subquery())) or 0

    sort_col = {
        "updated_at": Conversation.updated_at,
        "created_at": Conversation.created_at,
        "title": Conversation.title,
    }.get(sort_by, Conversation.updated_at)
    order_fn = asc if sort_order.lower() == "asc" else desc

    rows = (
        db.scalars(
            stmt.order_by(order_fn(sort_col), Conversation.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .unique()
        .all()
    )

    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return PaginatedResponse[ConversationSummaryResponse](
        items=[_conversation_to_summary(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_conversation_detail(db: Session, conversation_id: uuid.UUID) -> ConversationDetailResponse:
    """Fetch full conversation transcript and linked lead."""
    conv = (
        db.scalars(
            select(Conversation)
            .options(joinedload(Conversation.messages), joinedload(Conversation.lead))
            .where(Conversation.id == conversation_id)
        )
        .unique()
        .first()
    )
    if conv is None:
        raise NotFoundError("Conversation", conversation_id)

    return ConversationDetailResponse(
        id=conv.id,
        lead_id=conv.lead_id,
        title=conv.title,
        channel=conv.channel,
        status=conv.status,  # type: ignore[arg-type]
        extracted_fields=conv.extracted_fields or {},
        lead=LeadResponse.model_validate(conv.lead) if conv.lead else None,
        messages=[MessageResponse.model_validate(m) for m in conv.messages],
        is_demo=conv.is_demo,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
    )
