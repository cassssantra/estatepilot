"""Tests for appointment slot availability and transactional double-booking prevention."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def test_available_slots_and_double_booking_conflict(client: TestClient) -> None:
    slots_resp = client.get("/api/v1/appointments/available-slots")
    assert slots_resp.status_code == 200
    slots_data = slots_resp.json()
    assert len(slots_data["slots"]) > 0

    chosen_slot = slots_data["slots"][0]
    payload = {
        "property_id": "11111111-1111-4111-8111-111111111101",
        "scheduled_start": chosen_slot["scheduled_start"],
        "scheduled_end": chosen_slot["scheduled_end"],
        "visitor_name": "Jordan Rivera",
        "visitor_email": "jordan@example.com",
        "follow_up_consent": False,
    }

    # First booking succeeds
    first = client.post("/api/v1/appointments", json=payload)
    assert first.status_code == 201
    created = first.json()
    assert created["status"] == "confirmed"
    assert created["property_title"] == "Brickell Bayfront Glass Residence (Demo)"

    # Slot is no longer offered by available-slots
    refreshed = client.get("/api/v1/appointments/available-slots").json()
    remaining_starts = {s["scheduled_start"] for s in refreshed["slots"]}
    assert chosen_slot["scheduled_start"] not in remaining_starts

    # Second booking for the exact same slot fails with 409 Conflict
    second = client.post(
        "/api/v1/appointments",
        json={
            "property_id": "11111111-1111-4111-8111-111111111102",
            "scheduled_start": chosen_slot["scheduled_start"],
            "scheduled_end": chosen_slot["scheduled_end"],
            "visitor_name": "Second Visitor",
        },
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "APPOINTMENT_CONFLICT"

    # Cancelling the first appointment frees the slot for rebooking
    cancel_resp = client.patch(
        f"/api/v1/crm/appointments/{created['id']}",
        json={"status": "cancelled"},
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    rebook = client.post("/api/v1/appointments", json=payload)
    assert rebook.status_code == 201


def test_past_appointment_slot_rejected(client: TestClient) -> None:
    past_start = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    resp = client.post(
        "/api/v1/appointments",
        json={"scheduled_start": past_start},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_SLOT"
