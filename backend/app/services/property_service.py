"""Deterministic property filtering, matching, and CRUD service."""

from dataclasses import dataclass
import math
import uuid

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.property import Property
from app.schemas.common import PaginatedResponse
from app.schemas.property import PropertyCreate, PropertyResponse, PropertyUpdate


@dataclass
class PropertyFilterParams:
    """Query filters for property search and pagination."""

    search: str | None = None
    city: str | None = None
    locality: str | None = None
    property_type: str | None = None
    listing_type: str | None = None
    status: str | None = None
    min_price: float | None = None
    max_price: float | None = None
    bedrooms: int | None = None
    bathrooms: float | None = None
    min_area_sqft: int | None = None
    is_featured: bool | None = None
    page: int = 1
    page_size: int = 12
    sort_by: str = "created_at"
    sort_order: str = "desc"


SORTABLE_PROPERTY_COLUMNS = {
    "price": Property.price,
    "created_at": Property.created_at,
    "bedrooms": Property.bedrooms,
    "area_sqft": Property.area_sqft,
    "title": Property.title,
}


def list_properties(
    db: Session,
    filters: PropertyFilterParams,
    *,
    default_available_only: bool = True,
) -> PaginatedResponse[PropertyResponse]:
    """Filter, sort, and paginate properties deterministically."""
    stmt = select(Property)

    effective_status = filters.status
    if effective_status is None and default_available_only:
        effective_status = "available"

    if effective_status:
        stmt = stmt.where(Property.status == effective_status)
    if filters.city:
        stmt = stmt.where(func.lower(Property.city).contains(filters.city.strip().lower()))
    if filters.locality:
        loc = filters.locality.strip().lower()
        stmt = stmt.where(
            or_(
                func.lower(Property.locality).contains(loc),
                func.lower(Property.city).contains(loc),
            )
        )
    if filters.property_type:
        stmt = stmt.where(func.lower(Property.property_type) == filters.property_type.strip().lower())
    if filters.listing_type:
        stmt = stmt.where(func.lower(Property.listing_type) == filters.listing_type.strip().lower())
    if filters.min_price is not None:
        stmt = stmt.where(Property.price >= filters.min_price)
    if filters.max_price is not None:
        stmt = stmt.where(Property.price <= filters.max_price)
    if filters.bedrooms is not None:
        stmt = stmt.where(Property.bedrooms >= filters.bedrooms)
    if filters.bathrooms is not None:
        stmt = stmt.where(Property.bathrooms >= filters.bathrooms)
    if filters.min_area_sqft is not None:
        stmt = stmt.where(Property.area_sqft >= filters.min_area_sqft)
    if filters.is_featured is not None:
        stmt = stmt.where(Property.is_featured.is_(filters.is_featured))
    if filters.search:
        q = filters.search.strip().lower()
        stmt = stmt.where(
            or_(
                func.lower(Property.title).contains(q),
                func.lower(Property.description).contains(q),
                func.lower(Property.locality).contains(q),
                func.lower(Property.city).contains(q),
                func.lower(Property.address).contains(q),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    sort_col = SORTABLE_PROPERTY_COLUMNS.get(filters.sort_by, Property.created_at)
    order_fn = asc if filters.sort_order.lower() == "asc" else desc
    stmt = stmt.order_by(order_fn(sort_col), Property.id)

    offset = (filters.page - 1) * filters.page_size
    rows = db.scalars(stmt.offset(offset).limit(filters.page_size)).all()

    total_pages = max(1, math.ceil(total / filters.page_size)) if total > 0 else 1
    return PaginatedResponse[PropertyResponse](
        items=[PropertyResponse.model_validate(row) for row in rows],
        total=total,
        page=filters.page,
        page_size=filters.page_size,
        total_pages=total_pages,
    )


def match_properties_for_criteria(
    db: Session,
    *,
    listing_type: str | None = None,
    max_price: float | None = None,
    min_price: float | None = None,
    location: str | None = None,
    property_type: str | None = None,
    bedrooms: int | None = None,
    amenities_keywords: list[str] | None = None,
    limit: int = 4,
) -> list[Property]:
    """Deterministically match available database inventory against buyer/renter criteria."""
    stmt = select(Property).where(Property.status == "available")

    if listing_type in {"sale", "rent"}:
        stmt = stmt.where(Property.listing_type == listing_type)
    if min_price is not None:
        stmt = stmt.where(Property.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Property.price <= max_price)
    if property_type:
        stmt = stmt.where(func.lower(Property.property_type) == property_type.strip().lower())
    if bedrooms is not None:
        stmt = stmt.where(Property.bedrooms >= bedrooms)
    if location:
        loc = location.strip().lower()
        if loc != "miami":
            stmt = stmt.where(
                or_(
                    func.lower(Property.locality).contains(loc),
                    func.lower(Property.city).contains(loc),
                    func.lower(Property.address).contains(loc),
                )
            )
        else:
            stmt = stmt.where(
                or_(
                    func.lower(Property.city).contains("miami"),
                    func.lower(Property.address).contains("miami"),
                )
            )

    candidates = db.scalars(stmt.order_by(desc(Property.is_featured), asc(Property.price))).all()

    if not amenities_keywords:
        return list(candidates[:limit])

    keywords = [kw.strip().lower() for kw in amenities_keywords if kw.strip()]
    if not keywords:
        return list(candidates[:limit])

    def relevance_score(prop: Property) -> tuple[int, float]:
        haystack = " ".join(
            [prop.title, prop.description, prop.locality, *(prop.amenities or [])]
        ).lower()
        hits = sum(1 for kw in keywords if kw in haystack)
        return (-hits, float(prop.price))

    ranked = sorted(candidates, key=relevance_score)
    return ranked[:limit]


def get_property_or_404(db: Session, property_id: uuid.UUID) -> Property:
    """Fetch a property by UUID or raise NotFoundError."""
    prop = db.get(Property, property_id)
    if prop is None:
        raise NotFoundError("Property", property_id)
    return prop


def create_property(db: Session, payload: PropertyCreate) -> Property:
    """Create and persist a property record."""
    prop = Property(**payload.model_dump())
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


def update_property(db: Session, property_id: uuid.UUID, payload: PropertyUpdate) -> Property:
    """Update an existing property record."""
    prop = get_property_or_404(db, property_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(prop, field, value)
    db.commit()
    db.refresh(prop)
    return prop


def delete_property(db: Session, property_id: uuid.UUID) -> None:
    """Delete a property record."""
    prop = get_property_or_404(db, property_id)
    db.delete(prop)
    db.commit()
