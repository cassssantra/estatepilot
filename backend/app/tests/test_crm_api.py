"""Integration tests for all CRM API endpoints and health checks."""

from fastapi.testclient import TestClient


def test_health_endpoints(client: TestClient) -> None:
    for path in ("/health", "/api/v1/health"):
        resp = client.get(path)
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["database"] == "connected"
        assert body["demo_mode"] is True


def test_crm_dashboard_and_leads_endpoints(client: TestClient) -> None:
    overview = client.get("/api/v1/crm/dashboard/overview")
    assert overview.status_code == 200
    ov = overview.json()
    assert ov["total_leads"] == 6
    assert ov["total_properties"] == 10
    assert ov["available_properties"] == 9
    assert ov["total_conversations"] == 3

    stats = client.get("/api/v1/crm/leads/stats")
    assert stats.status_code == 200
    st = stats.json()
    assert st["total_leads"] == 6
    assert st["unconsented_with_contact"] >= 1

    leads = client.get("/api/v1/crm/leads?category=Hot&page=1&page_size=10")
    assert leads.status_code == 200
    lead_items = leads.json()["items"]
    assert len(lead_items) >= 1
    assert all(item["category"] == "Hot" for item in lead_items)

    # Patch lead #3 to grant follow-up consent and verify deterministic score increases by 10
    lead3_id = "22222222-2222-4222-8222-222222222203"
    before = client.get(f"/api/v1/crm/leads/{lead3_id}")
    assert before.status_code == 200
    old_score = before.json()["lead"]["score"]

    patched = client.patch(
        f"/api/v1/crm/leads/{lead3_id}",
        json={"follow_up_consent": True, "status": "contacted"},
    )
    assert patched.status_code == 200
    assert patched.json()["score"] == old_score + 10
    assert patched.json()["follow_up_consent"] is True


def test_crm_conversations_and_properties_crud(client: TestClient) -> None:
    convs = client.get("/api/v1/crm/conversations")
    assert convs.status_code == 200
    assert convs.json()["total"] == 3

    # Create property via CRM
    create_resp = client.post(
        "/api/v1/crm/properties",
        json={
            "title": "Brickell Sky Terrace Condo (Demo)",
            "description": "Fictional demo penthouse-level condo created during CRM API test.",
            "price": 1150000,
            "property_type": "condo",
            "listing_type": "sale",
            "bedrooms": 3,
            "bathrooms": 2.5,
            "area_sqft": 1820,
            "city": "Miami",
            "locality": "Brickell",
            "address": "999 Demo Brickell Ave, Unit 3201, Miami, FL 33131",
            "amenities": ["Bay View", "Pool"],
            "image_urls": ["/assets/demo/test.jpg"],
            "status": "available",
            "is_featured": False,
            "is_demo": True,
        },
    )
    assert create_resp.status_code == 201
    prop_id = create_resp.json()["id"]

    # Read, Patch, Delete property via CRM
    get_resp = client.get(f"/api/v1/crm/properties/{prop_id}")
    assert get_resp.status_code == 200

    patch_resp = client.patch(
        f"/api/v1/crm/properties/{prop_id}",
        json={"price": 1125000, "status": "under_offer"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["price"] == 1125000.0
    assert patch_resp.json()["status"] == "under_offer"

    del_resp = client.delete(f"/api/v1/crm/properties/{prop_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    after_del = client.get(f"/api/v1/crm/properties/{prop_id}")
    assert after_del.status_code == 404


def test_crm_appointments_list_and_delete(client: TestClient) -> None:
    appts = client.get("/api/v1/crm/appointments")
    assert appts.status_code == 200
    items = appts.json()["items"]
    assert len(items) == 3

    target_id = items[0]["id"]
    del_resp = client.delete(f"/api/v1/crm/appointments/{target_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True


def test_openapi_contains_all_contract_endpoints(client: TestClient) -> None:
    docs = client.get("/docs")
    assert docs.status_code == 200

    schema_resp = client.get("/api/v1/openapi.json")
    assert schema_resp.status_code == 200
    paths = schema_resp.json()["paths"]

    expected_paths = {
        "/health",
        "/api/v1/health",
        "/api/v1/properties",
        "/api/v1/properties/{property_id}",
        "/api/v1/appointments/available-slots",
        "/api/v1/appointments",
        "/api/v1/chat/message",
        "/api/v1/crm/dashboard/overview",
        "/api/v1/crm/leads",
        "/api/v1/crm/leads/{lead_id}",
        "/api/v1/crm/leads/stats",
        "/api/v1/crm/conversations",
        "/api/v1/crm/conversations/{conversation_id}",
        "/api/v1/crm/properties",
        "/api/v1/crm/properties/{property_id}",
        "/api/v1/crm/appointments",
        "/api/v1/crm/appointments/{appointment_id}",
    }
    assert expected_paths.issubset(set(paths.keys()))

