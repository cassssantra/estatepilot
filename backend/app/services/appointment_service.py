"""Deterministic appointment slot generation and transactional booking service."""

from datetime import date, datetime, time, timedelta, timezone
import math
import uuid
from zoneinfo import ZoneInfo

from sqlalchemy import and_, asc, desc, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.db.base import utcnow
from app.models.appointment import Appointment
from app.models.conversation import Conversation
from app.models.lead import Lead
from app.models.property import Property
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentUpdate,
    AvailableSlotResponse,
    AvailableSlotsListResponse,
)
from app.schemas.common import PaginatedResponse
from app.services.lead_scoring import apply_lead_score

ACTIVE_APPOINTMENT_STATUSES = ("pending", "confirmed")


def _to_utc(dt: datetime) -> datetime:
    """Normalize a datetime to UTC (assuming UTC if naive)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_slot_label(start_utc: datetime, end_utc: datetime, tz: ZoneInfo) -> str:
    """Format a human-readable slot label in the agency timezone."""
    local_start = start_utc.astimezone(tz)
    local_end = end_utc.astimezone(tz)
    tz_abbr = local_start.tzname() or "ET"
    start_str = local_start.strftime("%a, %b %d · %I:%M %p").replace(" 0", " ")
    end_str = local_end.strftime("%I:%M %p").lstrip("0")
    return f"{start_str} - {end_str} {tz_abbr}"


def to_appointment_response(appointment: Appointment) -> AppointmentResponse:
    """Serialize Appointment ORM model including optional property title."""
    return AppointmentResponse(
        id=appointment.id,
        lead_id=appointment.lead_id,
        conversation_id=appointment.conversation_id,
        property_id=appointment.property_id,
        property_title=appointment.property.title if appointment.property else None,
        scheduled_start=appointment.scheduled_start,
        scheduled_end=appointment.scheduled_end,
        visitor_name=appointment.visitor_name,
        visitor_email=appointment.visitor_email,
        visitor_phone=appointment.visitor_phone,
        notes=appointment.notes,
        status=appointment.status,  # type: ignore[arg-type]
        is_demo=appointment.is_demo,
        created_at=appointment.created_at,
        updated_at=appointment.updated_at,
    )


def get_available_slots(
    db: Session,
    *,
    target_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    property_id: uuid.UUID | None = None,
    now: datetime | None = None,
) -> AvailableSlotsListResponse:
    """Generate available viewing slots from backend business hours and active bookings."""
    settings = get_settings()
    tz = ZoneInfo(settings.APPOINTMENT_TIMEZONE)
    now_utc = _to_utc(now) if now else utcnow()

    if property_id is not None and db.get(Property, property_id) is None:
        raise NotFoundError("Property", property_id)

    local_today = now_utc.astimezone(tz).date()
    if target_date is not None:
        range_start = target_date
        range_end = target_date
    elif start_date is not None or end_date is not None:
        range_start = start_date or (local_today + timedelta(days=1))
        range_end = end_date or (range_start + timedelta(days=2))
    else:
        range_start = local_today + timedelta(days=1)
        range_end = range_start + timedelta(days=2)

    if range_end < range_start:
        raise BadRequestError("INVALID_DATE_RANGE", "end_date must be on or after start_date.")
    if (range_end - range_start).days > 14:
        raise BadRequestError("INVALID_DATE_RANGE", "Date range cannot exceed 14 days.")

    window_start_local = datetime.combine(
        range_start, time(hour=settings.APPOINTMENT_DAY_START_HOUR), tzinfo=tz
    )
    window_end_local = datetime.combine(
        range_end, time(hour=settings.APPOINTMENT_DAY_END_HOUR), tzinfo=tz
    )

    existing_bookings = db.scalars(
        select(Appointment).where(
            Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
            Appointment.scheduled_start < window_end_local.astimezone(timezone.utc),
            Appointment.scheduled_end > window_start_local.astimezone(timezone.utc),
        )
    ).all()

    slot_delta = timedelta(minutes=settings.APPOINTMENT_SLOT_DURATION_MINUTES)
    slots: list[AvailableSlotResponse] = []

    current_day = range_start
    while current_day <= range_end:
        slot_local = datetime.combine(
            current_day, time(hour=settings.APPOINTMENT_DAY_START_HOUR), tzinfo=tz
        )
        day_close_local = datetime.combine(
            current_day, time(hour=settings.APPOINTMENT_DAY_END_HOUR), tzinfo=tz
        )
        while slot_local + slot_delta <= day_close_local:
            slot_start_utc = slot_local.astimezone(timezone.utc)
            slot_end_utc = (slot_local + slot_delta).astimezone(timezone.utc)

            if slot_start_utc > now_utc:
                is_taken = any(
                    _to_utc(b.scheduled_start) < slot_end_utc
                    and _to_utc(b.scheduled_end) > slot_start_utc
                    for b in existing_bookings
                )
                if not is_taken:
                    slots.append(
                        AvailableSlotResponse(
                            scheduled_start=slot_start_utc,
                            scheduled_end=slot_end_utc,
                            display_label=_format_slot_label(slot_start_utc, slot_end_utc, tz),
                            available=True,
                        )
                    )
            slot_local += slot_delta
        current_day += timedelta(days=1)

    return AvailableSlotsListResponse(
        timezone=settings.APPOINTMENT_TIMEZONE,
        property_id=property_id,
        slots=slots,
    )


def _ensure_no_overlap(
    db: Session,
    *,
    start_utc: datetime,
    end_utc: datetime,
    exclude_appointment_id: uuid.UUID | None = None,
) -> None:
    """Lock and verify no active overlapping appointment exists."""
    stmt = select(Appointment).where(
        Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
        Appointment.scheduled_start < end_utc,
        Appointment.scheduled_end > start_utc,
    )
    if exclude_appointment_id is not None:
        stmt = stmt.where(Appointment.id != exclude_appointment_id)

    if db.bind is not None and db.bind.dialect.name == "postgresql":
        stmt = stmt.with_for_update()

    conflict = db.scalars(stmt).first()
    if conflict is not None:
        raise ConflictError(
            code="APPOINTMENT_CONFLICT",
            message="The requested viewing slot is no longer available.",
            details={
                "scheduled_start": start_utc.isoformat(),
                "scheduled_end": end_utc.isoformat(),
            },
        )


def book_appointment(
    db: Session,
    payload: AppointmentCreate,
    *,
    now: datetime | None = None,
) -> Appointment:
    """Revalidate slot availability and persist booking transactionally."""
    settings = get_settings()
    now_utc = _to_utc(now) if now else utcnow()

    start_utc = _to_utc(payload.scheduled_start)
    end_utc = (
        _to_utc(payload.scheduled_end)
        if payload.scheduled_end is not None
        else start_utc + timedelta(minutes=settings.APPOINTMENT_SLOT_DURATION_MINUTES)
    )

    if start_utc <= now_utc:
        raise BadRequestError(
            code="INVALID_SLOT",
            message="Appointments must be scheduled for a future time slot.",
        )

    if payload.property_id is not None and db.get(Property, payload.property_id) is None:
        raise NotFoundError("Property", payload.property_id)

    lead: Lead | None = None
    if payload.lead_id is not None:
        lead = db.get(Lead, payload.lead_id)
        if lead is None:
            raise NotFoundError("Lead", payload.lead_id)

    conversation: Conversation | None = None
    if payload.conversation_id is not None:
        conversation = db.get(Conversation, payload.conversation_id)
        if conversation is None:
            raise NotFoundError("Conversation", payload.conversation_id)
        if lead is None and conversation.lead_id is not None:
            lead = db.get(Lead, conversation.lead_id)

    _ensure_no_overlap(db, start_utc=start_utc, end_utc=end_utc)

    appointment = Appointment(
        lead_id=lead.id if lead else payload.lead_id,
        conversation_id=conversation.id if conversation else payload.conversation_id,
        property_id=payload.property_id,
        scheduled_start=start_utc,
        scheduled_end=end_utc,
        visitor_name=payload.visitor_name,
        visitor_email=str(payload.visitor_email) if payload.visitor_email else None,
        visitor_phone=payload.visitor_phone,
        notes=payload.notes,
        status="confirmed",
        is_demo=True,
    )
    db.add(appointment)

    if lead is not None:
        if payload.visitor_name and not lead.name:
            lead.name = payload.visitor_name
        if payload.visitor_email and not lead.email:
            lead.email = str(payload.visitor_email)
        if payload.visitor_phone and not lead.phone:
            lead.phone = payload.visitor_phone
        if payload.follow_up_consent is True:
            lead.follow_up_consent = True
        if lead.status in {"new", "contacted", "qualified"}:
            lead.status = "viewing_scheduled"
        user_msg_count = 0
        if conversation is not None:
            user_msg_count = sum(1 for m in conversation.messages if m.role == "user")
        apply_lead_score(lead, user_message_count=user_msg_count, has_appointment=True)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code="APPOINTMENT_CONFLICT",
            message="The requested viewing slot is no longer available.",
        ) from exc

    db.refresh(appointment)
    # Eagerly load property relationship for serialization
    return db.scalars(
        select(Appointment)
        .options(joinedload(Appointment.property))
        .where(Appointment.id == appointment.id)
    ).one()


def list_appointments(
    db: Session,
    *,
    status_filter: str | None = None,
    property_id: uuid.UUID | None = None,
    lead_id: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "scheduled_start",
    sort_order: str = "asc",
) -> PaginatedResponse[AppointmentResponse]:
    """List appointments with filtering, sorting, and pagination."""
    stmt = select(Appointment).options(joinedload(Appointment.property))

    if status_filter:
        stmt = stmt.where(Appointment.status == status_filter)
    if property_id is not None:
        stmt = stmt.where(Appointment.property_id == property_id)
    if lead_id is not None:
        stmt = stmt.where(Appointment.lead_id == lead_id)
    if date_from is not None:
        stmt = stmt.where(Appointment.scheduled_start >= _to_utc(date_from))
    if date_to is not None:
        stmt = stmt.where(Appointment.scheduled_start <= _to_utc(date_to))

    count_stmt = select(func.count()).select_from(
        stmt.options().with_only_columns(Appointment.id).subquery()
    )
    total = db.scalar(count_stmt) or 0

    sort_col = {
        "scheduled_start": Appointment.scheduled_start,
        "created_at": Appointment.created_at,
        "status": Appointment.status,
    }.get(sort_by, Appointment.scheduled_start)
    order_fn = asc if sort_order.lower() == "asc" else desc

    rows = db.scalars(
        stmt.order_by(order_fn(sort_col), Appointment.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return PaginatedResponse[AppointmentResponse](
        items=[to_appointment_response(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def update_appointment(
    db: Session,
    appointment_id: uuid.UUID,
    payload: AppointmentUpdate,
) -> Appointment:
    """Update appointment status or reschedule with transactional overlap validation."""
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise NotFoundError("Appointment", appointment_id)

    updates = payload.model_dump(exclude_unset=True)
    if "property_id" in updates and updates["property_id"] is not None:
        if db.get(Property, updates["property_id"]) is None:
            raise NotFoundError("Property", updates["property_id"])

    new_start = _to_utc(updates.get("scheduled_start", appointment.scheduled_start))
    new_end = _to_utc(updates.get("scheduled_end", appointment.scheduled_end))
    if new_end <= new_start:
        raise BadRequestError("INVALID_SLOT", "scheduled_end must be after scheduled_start.")

    new_status = updates.get("status", appointment.status)
    if new_status in ACTIVE_APPOINTMENT_STATUSES:
        _ensure_no_overlap(
            db,
            start_utc=new_start,
            end_utc=new_end,
            exclude_appointment_id=appointment.id,
        )

    for key, value in updates.items():
        if key in {"scheduled_start", "scheduled_end"} and value is not None:
            setattr(appointment, key, _to_utc(value))
        elif key == "visitor_email" and value is not None:
            setattr(appointment, key, str(value))
        else:
            setattr(appointment, key, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code="APPOINTMENT_CONFLICT",
            message="The requested viewing slot is no longer available.",
        ) from exc

    return db.scalars(
        select(Appointment)
        .options(joinedload(Appointment.property))
        .where(Appointment.id == appointment.id)
    ).one()


def delete_appointment(db: Session, appointment_id: uuid.UUID) -> None:
    """Delete an appointment record."""
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise NotFoundError("Appointment", appointment_id)
    db.delete(appointment)
    db.commit()
