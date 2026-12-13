"""Pydantic schemas for Property resources."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field


PropertyType = Literal[
    "condo",
    "penthouse",
    "villa",
    "townhouse",
    "single_family",
    "apartment",
    "commercial",
]
ListingType = Literal["sale", "rent"]
PropertyStatus = Literal["available", "under_offer", "sold", "rented", "off_market"]


class PropertyBase(BaseModel):
    """Shared property attributes."""

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10)
    price: float = Field(..., gt=0)
    property_type: PropertyType
    listing_type: ListingType = "sale"
    bedrooms: int = Field(..., ge=0, le=50)
    bathrooms: float = Field(..., ge=0, le=50)
    area_sqft: int = Field(..., gt=0)
    city: str = Field(default="Miami", min_length=2, max_length=100)
    locality: str = Field(..., min_length=2, max_length=120)
    address: str = Field(..., min_length=5, max_length=255)
    amenities: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    status: PropertyStatus = "available"
    is_featured: bool = False
    is_demo: bool = True
    demo_disclaimer: str = "Fictional demo listing for Skyline Realty showcase only."


class PropertyCreate(PropertyBase):
    """Payload for creating a property via CRM."""


class PropertyUpdate(BaseModel):
    """Partial payload for updating a property via CRM."""

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=10)
    price: float | None = Field(default=None, gt=0)
    property_type: PropertyType | None = None
    listing_type: ListingType | None = None
    bedrooms: int | None = Field(default=None, ge=0, le=50)
    bathrooms: float | None = Field(default=None, ge=0, le=50)
    area_sqft: int | None = Field(default=None, gt=0)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    locality: str | None = Field(default=None, min_length=2, max_length=120)
    address: str | None = Field(default=None, min_length=5, max_length=255)
    amenities: list[str] | None = None
    image_urls: list[str] | None = None
    status: PropertyStatus | None = None
    is_featured: bool | None = None
    is_demo: bool | None = None
    demo_disclaimer: str | None = None


class PropertyResponse(PropertyBase):
    """Property API representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class PropertySummary(BaseModel):
    """Compact property representation embedded in chat recommendations."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    price: float
    property_type: str
    listing_type: str
    bedrooms: int
    bathrooms: float
    area_sqft: int
    city: str
    locality: str
    address: str
    amenities: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    status: str
    is_demo: bool
    demo_disclaimer: str
