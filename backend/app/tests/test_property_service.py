"""Tests for deterministic property filtering, matching, and Customer Property API."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.property_service import match_properties_for_criteria


def test_match_properties_deterministic_condo_under_900k(seeded_db: Session) -> None:
    matches = match_properties_for_criteria(
        seeded_db,
        listing_type="sale",
        max_price=900000,
        location="Miami",
        property_type="condo",
        bedrooms=2,
    )
    assert len(matches) >= 2
    for prop in matches:
        assert prop.status == "available"
        assert prop.property_type == "condo"
        assert prop.bedrooms >= 2
        assert float(prop.price) <= 900000


def test_match_properties_returns_empty_when_no_inventory_fits(seeded_db: Session) -> None:
    matches = match_properties_for_criteria(
        seeded_db,
        listing_type="sale",
        max_price=150000,
        location="Brickell",
        property_type="penthouse",
        bedrooms=5,
    )
    assert matches == []


def test_public_properties_endpoint_filters_and_pagination(client: TestClient) -> None:
    resp = client.get("/api/v1/properties?property_type=condo&max_price=900000&page=1&page_size=2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert data["total"] >= 2
    assert len(data["items"]) <= 2
    for item in data["items"]:
        assert item["property_type"] == "condo"
        assert item["price"] <= 900000
        assert item["is_demo"] is True


def test_public_property_detail_and_404(client: TestClient) -> None:
    prop_id = "11111111-1111-4111-8111-111111111101"
    resp = client.get(f"/api/v1/properties/{prop_id}")
    assert resp.status_code == 200
    assert resp.json()["locality"] == "Brickell"

    missing = client.get("/api/v1/properties/99999999-9999-4999-8999-999999999999")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"
