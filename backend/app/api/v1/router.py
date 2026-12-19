"""Version 1 API router aggregation."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.v1 import appointments, auth, chat, crm, properties
from app.core.config import get_settings
from app.schemas.common import HealthResponse

api_router = APIRouter()
api_router.include_router(properties.router)
api_router.include_router(appointments.router)
api_router.include_router(chat.router)
api_router.include_router(auth.router)
api_router.include_router(crm.router)


@api_router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_v1(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify API and database connectivity."""
    settings = get_settings()
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    return HealthResponse(
        status="ok" if db_status == "connected" else "degraded",
        service=settings.APP_NAME,
        database=db_status,
        demo_mode=True,
    )
