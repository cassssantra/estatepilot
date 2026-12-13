"""Tests for Customer Chat API contract, DB grounding, and persistence."""

from fastapi.testclient import TestClient

from app.services.chat_service import extract_qualification_fields


def test_chat_flow_recommends_db_properties_and_scores_lead(client: TestClient) -> None:
    # Turn 1: Buyer criteria without contact details
    resp1 = client.post(
        "/api/v1/chat/message",
        json={
            "conversation_id": None,
            "message": "I'm looking for a 2-bedroom condo in Miami under $900,000",
        },
    )
    assert resp1.status_code == 200
    data1 = resp1.json()
    conv_id = data1["conversation_id"]
    assert conv_id is not None
    assert len(data1["recommendations"]) >= 1
    for rec in data1["recommendations"]:
        assert rec["property_type"] == "condo"
        assert rec["bedrooms"] >= 2
        assert rec["price"] <= 900000
        assert rec["is_demo"] is True

    assert data1["lead"]["intent"] == "buy"
    assert data1["lead"]["score"] >= 40  # Warm even without contact info
    assert data1["lead"]["category"] in {"Warm", "Hot"}
    assert data1["lead"]["follow_up_consent"] is False

    # Turn 2: Provide timeline + email WITHOUT consent -> consent remains False
    resp2 = client.post(
        "/api/v1/chat/message",
        json={
            "conversation_id": conv_id,
            "message": "Planning to move next month. My email is sam@example.com. Can we schedule a viewing?",
        },
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["conversation_id"] == conv_id
    assert data2["lead"]["follow_up_consent"] is False
    assert data2["lead"]["category"] == "Hot"
    assert len(data2["available_slots"]) > 0

    # Verify conversation persisted in CRM
    crm_conv = client.get(f"/api/v1/crm/conversations/{conv_id}")
    assert crm_conv.status_code == 200
    messages = crm_conv.json()["messages"]
    assert len(messages) == 4
    assert [m["role"] for m in messages] == ["user", "assistant", "user", "assistant"]


def test_chat_no_matching_inventory_reports_honestly(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/chat/message",
        json={
            "conversation_id": None,
            "message": "I want to buy a 6-bedroom penthouse in Brickell under $200,000",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["recommendations"] == []
    assert "did not find" in data["assistant_message"].lower()


def test_chat_qualification_extracts_natural_relative_timeline():
    fields = extract_qualification_fields(
        "I am planning to move in 3 months",
        {"intent": "buy", "preferred_location": "Miami"},
    )
    assert fields["timeline"] == "1_3_months"

    fields = extract_qualification_fields(
        "I can move after 90 days",
        {"intent": "buy", "preferred_location": "Miami"},
    )
    assert fields["timeline"] == "1_3_months"
