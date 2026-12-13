"""FastAPI application entrypoint for EstatePilot AI Backend."""

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.schemas.common import HealthResponse


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description=(
            "Backend API for Skyline Realty (Miami) — EstatePilot AI Sales Assistant & CRM Demo. "
            "All seeded listings, leads, conversations, and appointments are fictional demo data. "
            "Demo limitation: CRM endpoints are unauthenticated in this demo build."
        ),
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)
    application.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @application.get("/health", response_model=HealthResponse, tags=["Health"])
    def health_root(db: Session = Depends(get_db)) -> HealthResponse:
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

    return application


app = create_app()
