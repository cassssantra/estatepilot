"""Customer-facing Property endpoints."""

from typing import Literal
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.property import PropertyResponse
from app.services.property_service import PropertyFilterParams, get_property_or_404, list_properties

router = APIRouter(prefix="/properties", tags=["Customer - Properties"])


@router.get("", response_model=PaginatedResponse[PropertyResponse])
def get_public_properties(
    search: str | None = Query(default=None, description="Keyword search across title, locality, address"),
    city: str | None = Query(default=None),
    locality: str | None = Query(default=None),
    property_type: str | None = Query(default=None),
    listing_type: Literal["sale", "rent"] | None = Query(default=None),
    status: str | None = Query(default="available"),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    bedrooms: int | None = Query(default=None, ge=0),
    bathrooms: float | None = Query(default=None, ge=0),
    min_area_sqft: int | None = Query(default=None, gt=0),
    is_featured: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    sort_by: Literal["price", "created_at", "bedrooms", "area_sqft", "title"] = Query(
        default="created_at"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PropertyResponse]:
    """List fictional Skyline Realty demo properties with filtering and pagination."""
    filters = PropertyFilterParams(
        search=search,
        city=city,
        locality=locality,
        property_type=property_type,
        listing_type=listing_type,
        status=status,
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
    return list_properties(db, filters, default_available_only=True)


@router.get("/{property_id}", response_model=PropertyResponse)
def get_public_property(
    property_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> PropertyResponse:
    """Fetch full details for a single demo property."""
    prop = get_property_or_404(db, property_id)
    return PropertyResponse.model_validate(prop)
