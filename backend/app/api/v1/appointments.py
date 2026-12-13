"""Customer-facing Appointment availability and booking endpoints."""

from datetime import date
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AvailableSlotsListResponse,
)
from app.services.appointment_service import (
    book_appointment,
    get_available_slots,
    to_appointment_response,
)

router = APIRouter(prefix="/appointments", tags=["Customer - Appointments"])


@router.get("/available-slots", response_model=AvailableSlotsListResponse)
def list_available_slots(
    date: date | None = Query(default=None, description="Specific YYYY-MM-DD date in agency timezone"),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    property_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> AvailableSlotsListResponse:
    """Return unbooked viewing slots from backend calendar availability."""
    return get_available_slots(
        db,
        target_date=date,
        start_date=start_date,
        end_date=end_date,
        property_id=property_id,
    )


@router.post("", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    """Validate slot availability and transactionally book a viewing appointment."""
    appointment = book_appointment(db, payload)
    return to_appointment_response(appointment)
