"""Integration tests verifying Agent 2 against Agent 1's finalized REST API contract."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx
import pytest
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse

from estatepilot_ai import Agent1Gateway, ChatTurnInput, ConversationNotFoundError, Settings
from estatepilot_ai.adapters.agent1_adapter import _hydrate_memory
from estatepilot_ai.api import create_app
from estatepilot_ai.schemas import AssistantMemory, ChatMessage, ConversationFlags, Preferences, SearchCriteria
from estatepilot_ai.testing import FakeLLM


PROP_1_ID = "11111111-1111-1111-1111-111111111111"
PROP_2_ID = "22222222-2222-2222-2222-222222222222"
PROP_SOLD_ID = "33333333-3333-3333-3333-333333333333"
CONV_ID = "44444444-4444-4444-4444-444444444444"
LEAD_ID = "55555555-5555-5555-5555-555555555555"
APPT_ID = "66666666-6666-6666-6666-666666666666"


def build_contract_backend() -> tuple[FastAPI, dict[str, Any]]:
    """In-memory FastAPI double strictly implementing Agent 1's documented REST contract."""
    state: dict[str, Any] = {
        "properties": [
            {
                "id": PROP_1_ID,
                "title": "Brickell Bayfront Glass Residence (Demo)",
                "description": "Demo 2-bedroom condo with bay view and pool.",
                "price": 845000.0,
                "property_type": "condo",
                "listing_type": "sale",
                "bedrooms": 2,
                "bathrooms": 2.0,
                "area_sqft": 1340,
                "city": "Miami",
                "locality": "Brickell",
                "address": "1450 Demo Brickell Bay Dr, Unit 2402, Miami, FL 33131",
                "amenities": ["pool", "bay view", "gym"],
                "image_urls": ["/assets/demo/brickell-condo-1.jpg"],
                "status": "available",
                "is_featured": True,
                "is_demo": True,
                "demo_disclaimer": "Fictional Skyline Realty demo listing.",
                "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-01T00:00:00Z",
            },
            {
                "id": PROP_2_ID,
                "title": "Coral Gables Family Villa (Demo)",
                "description": "Demo single-family home with garden and garage.",
                "price": 1250000.0,
                "property_type": "single_family",
                "listing_type": "sale",
                "bedrooms": 4,
                "bathrooms": 3.5,
                "area_sqft": 2800,
                "city": "Miami",
                "locality": "Coral Gables",
                "address": "220 Demo Alhambra Cir, Coral Gables, FL 33134",
                "amenities": ["garage", "garden"],
                "image_urls": ["/assets/demo/gables-1.jpg"],
                "status": "available",
                "is_featured": False,
                "is_demo": True,
                "demo_disclaimer": "Fictional Skyline Realty demo listing.",
                "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-01T00:00:00Z",
            },
            {
                "id": PROP_SOLD_ID,
                "title": "Wynwood Under Offer Condo (Demo)",
                "description": "Unavailable demo listing.",
                "price": 690000.0,
                "property_type": "condo",
                "listing_type": "sale",
                "bedrooms": 2,
                "bathrooms": 2.0,
                "area_sqft": 1100,
                "city": "Miami",
                "locality": "Wynwood",
                "address": "99 Demo Wynwood Ave, Miami, FL 33127",
                "amenities": ["balcony"],
                "image_urls": [],
                "status": "under_offer",
                "is_featured": False,
                "is_demo": True,
                "demo_disclaimer": "Fictional Skyline Realty demo listing.",
                "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-01T00:00:00Z",
            },
        ],
        "slots": [
            {
                "scheduled_start": "2026-12-12T14:00:00Z",
                "scheduled_end": "2026-12-12T15:00:00Z",
                "display_label": "Sat, Dec 12 · 9:00 AM - 10:00 AM EST",
                "available": True,
            },
            {
                "scheduled_start": "2026-12-12T16:00:00Z",
                "scheduled_end": "2026-12-12T17:00:00Z",
                "display_label": "Sat, Dec 12 · 11:00 AM - 12:00 PM EST",
                "available": True,
            },
            {
                "scheduled_start": "2026-12-12T18:00:00Z",
                "scheduled_end": "2026-12-12T19:00:00Z",
                "display_label": "Sat, Dec 12 · 1:00 PM - 2:00 PM EST",
                "available": False,
            },
        ],
        "booked_starts": set(),
        "leads": {
            LEAD_ID: {
                "id": LEAD_ID,
                "name": None,
                "email": None,
                "phone": None,
                "intent": "buy",
                "budget_min": None,
                "budget_max": 900000.0,
                "preferred_location": "Miami",
                "property_type": "condo",
                "bedrooms": 2,
                "timeline": None,
                "requirements": [],
                "notes": None,
                "score": 55,
                "score_breakdown": {"intent": 20, "budget": 15, "timeline": 0, "requirements": 20, "contact_consent": 0, "engagement": 0},
                "category": "Warm",
                "follow_up_consent": False,
                "status": "new",
                "source": "ai_chat",
                "is_demo": True,
                "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-01T00:00:00Z",
            }
        },
        "conversations": {
            CONV_ID: {
                "id": CONV_ID,
                "lead_id": LEAD_ID,
                "title": "Miami 2-bed condo search",
                "channel": "web_chat",
                "status": "active",
                "extracted_fields": {
                    "intent": "buy",
                    "budget_max": 900000.0,
                    "preferred_location": "Miami",
                    "property_type": "condo",
                    "bedrooms": 2,
                },
                "is_demo": True,
                "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-01T00:00:00Z",
                "messages": [
                    {
                        "id": "m-1",
                        "conversation_id": CONV_ID,
                        "role": "user",
                        "content": "I'm looking for a 2-bedroom condo in Miami under $900,000",
                        "recommended_property_ids": [],
                        "timestamp": "2026-12-01T00:00:01Z",
                    },
                    {
                        "id": "m-2",
                        "conversation_id": CONV_ID,
                        "role": "assistant",
                        "content": "I found Brickell Bayfront Glass Residence (Demo).",
                        "recommended_property_ids": [PROP_1_ID],
                        "timestamp": "2026-12-01T00:00:02Z",
                    },
                ],
                "lead": None,  # filled dynamically
            }
        },
        "requests": [],
    }

    backend = FastAPI()

    @backend.get("/api/v1/properties")
    async def list_properties(
        search: str | None = None,
        property_type: str | None = None,
        listing_type: str | None = None,
        status: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        bedrooms: int | None = None,
        bathrooms: float | None = None,
        page: int = Query(1, ge=1),
        page_size: int = Query(12, ge=1, le=100),
    ):
        state["requests"].append(("GET /api/v1/properties", {
            "search": search, "property_type": property_type, "listing_type": listing_type,
            "status": status, "min_price": min_price, "max_price": max_price,
            "bedrooms": bedrooms, "bathrooms": bathrooms, "page": page, "page_size": page_size,
        }))
        items = list(state["properties"])
        if status:
            items = [p for p in items if p["status"] == status]
        if listing_type:
            items = [p for p in items if p["listing_type"] == listing_type]
        if property_type:
            items = [p for p in items if p["property_type"] == property_type]
        if min_price is not None:
            items = [p for p in items if p["price"] >= min_price]
        if max_price is not None:
            items = [p for p in items if p["price"] <= max_price]
        if bedrooms is not None:
            items = [p for p in items if p["bedrooms"] == bedrooms]
        if bathrooms is not None:
            items = [p for p in items if p["bathrooms"] >= bathrooms]
        if search:
            q = search.lower()
            items = [
                p for p in items
                if q in f"{p['title']} {p['description']} {p['city']} {p['locality']} {p['address']}".lower()
            ]
        total = len(items)
        start = (page - 1) * page_size
        sliced = items[start : start + page_size]
        return {
            "items": sliced,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size if total else 0,
        }

    @backend.get("/api/v1/properties/{property_id}")
    async def get_property(property_id: str):
        state["requests"].append(("GET /api/v1/properties/{id}", property_id))
        prop = next((p for p in state["properties"] if p["id"] == property_id), None)
        if not prop:
            return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "Property not found", "details": None}})
        return prop

    @backend.get("/api/v1/appointments/available-slots")
    async def available_slots(
        date: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        property_id: str | None = None,
    ):
        state["requests"].append(("GET /api/v1/appointments/available-slots", {
            "date": date, "start_date": start_date, "end_date": end_date, "property_id": property_id,
        }))
        slots = [
            {**s, "available": s["available"] and s["scheduled_start"] not in state["booked_starts"]}
            for s in state["slots"]
        ]
        return {"timezone": "America/New_York", "property_id": property_id, "slots": slots}

    @backend.post("/api/v1/appointments", status_code=201)
    async def create_appointment(payload: dict[str, Any]):
        state["requests"].append(("POST /api/v1/appointments", payload))
        start_iso = payload["scheduled_start"]
        norm_start = datetime.fromisoformat(start_iso.replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if norm_start in state["booked_starts"]:
            return JSONResponse(
                status_code=409,
                content={"error": {"code": "APPOINTMENT_CONFLICT", "message": "The requested viewing slot is no longer available.", "details": None}},
            )
        state["booked_starts"].add(norm_start)
        return {
            "id": APPT_ID,
            "lead_id": payload.get("lead_id"),
            "conversation_id": payload.get("conversation_id"),
            "property_id": payload.get("property_id"),
            "scheduled_start": payload["scheduled_start"],
            "scheduled_end": payload["scheduled_end"],
            "visitor_name": payload.get("visitor_name"),
            "visitor_email": payload.get("visitor_email"),
            "visitor_phone": payload.get("visitor_phone"),
            "notes": payload.get("notes"),
            "status": "confirmed",
            "is_demo": True,
            "created_at": "2026-12-10T00:00:00Z",
            "updated_at": "2026-12-10T00:00:00Z",
        }

    @backend.get("/api/v1/crm/conversations/{conversation_id}")
    async def get_conversation(conversation_id: str):
        state["requests"].append(("GET /api/v1/crm/conversations/{id}", conversation_id))
        convo = state["conversations"].get(conversation_id)
        if not convo:
            return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "Conversation not found", "details": None}})
        out = dict(convo)
        out["lead"] = state["leads"].get(convo["lead_id"])
        return out

    @backend.patch("/api/v1/crm/leads/{lead_id}")
    async def patch_lead(lead_id: str, payload: dict[str, Any]):
        state["requests"].append(("PATCH /api/v1/crm/leads/{id}", payload))
        lead = state["leads"].get(lead_id)
        if not lead:
            return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "Lead not found", "details": None}})
        lead.update(payload)
        score = 35
        if lead.get("budget_max"):
            score += 20
        if lead.get("timeline"):
            score += 20
        if lead.get("follow_up_consent"):
            score += 15
        lead["score"] = min(score, 100)
        lead["category"] = "Hot" if lead["score"] >= 75 else ("Warm" if lead["score"] >= 45 else "Cold")
        return lead

    return backend, state


async def test_gateway_search_maps_contract_query_and_pagination():
    backend, state = build_contract_backend()
    gw = Agent1Gateway("http://backend.test", transport=httpx.ASGITransport(app=backend))

    res = await gw.search_properties(
        SearchCriteria(intent="buy", budget_max=900000, location="Miami", property_type="condo", bedrooms=2, limit=3)
    )
    assert len(res.properties) == 1
    assert res.properties[0].id == PROP_1_ID
    assert res.properties[0].listing_type == "sale"
    assert res.properties[0].is_demo is True

    _, sent_params = state["requests"][-1]
    assert sent_params["listing_type"] == "sale"
    assert sent_params["property_type"] == "condo"
    assert sent_params["max_price"] == 900000.0
    assert sent_params["bedrooms"] == 2
    assert sent_params["status"] == "available"
    assert sent_params["search"] == "Miami"
    assert sent_params["page"] == 1
    assert sent_params["page_size"] == 3


async def test_gateway_maps_house_to_single_family_enum():
    backend, _ = build_contract_backend()
    gw = Agent1Gateway("http://backend.test", transport=httpx.ASGITransport(app=backend))

    res = await gw.search_properties(SearchCriteria(intent="buy", property_type="house", location="Miami", limit=3))
    assert [p.id for p in res.properties] == [PROP_2_ID]
    assert res.properties[0].property_type == "single_family"


async def test_gateway_slots_and_booking_handle_201_and_409_conflict():
    backend, state = build_contract_backend()
    gw = Agent1Gateway("http://backend.test", transport=httpx.ASGITransport(app=backend))

    slots = await gw.get_available_slots(gw_query := __import__("estatepilot_ai.schemas", fromlist=["SlotQuery"]).SlotQuery(property_id=PROP_1_ID, days_ahead=5, limit=5))
    assert len(slots) == 2  # available=False slot is excluded
    assert slots[0].display_label == "Sat, Dec 12 · 9:00 AM - 10:00 AM EST"

    from estatepilot_ai.schemas import BookingRequest

    ok = await gw.book_appointment(
        BookingRequest(
            conversation_id=CONV_ID,
            lead_id=LEAD_ID,
            property_id=PROP_1_ID,
            scheduled_start=slots[0].scheduled_start,
            scheduled_end=slots[0].scheduled_end,
            visitor_name="Jordan Rivera",
            visitor_email="jordan@example.com",
            follow_up_consent=False,
        )
    )
    assert ok.status == "confirmed"
    assert ok.appointment is not None and ok.appointment.id == APPT_ID
    assert ok.appointment.scheduled_start == slots[0].scheduled_start

    # Second booking for the same slot returns HTTP 409 -> status="conflict"
    conflict = await gw.book_appointment(
        BookingRequest(
            conversation_id=CONV_ID,
            lead_id=LEAD_ID,
            property_id=PROP_1_ID,
            scheduled_start=slots[0].scheduled_start,
            scheduled_end=slots[0].scheduled_end,
        )
    )
    assert conflict.status == "conflict"
    assert conflict.error_code == "APPOINTMENT_CONFLICT"
    assert any(r[0] == "POST /api/v1/appointments" for r in state["requests"])


async def test_ai_agent_url_first_turn_search_and_no_duplicate_scoring():
    backend, state = build_contract_backend()
    gw = Agent1Gateway("http://backend.test", transport=httpx.ASGITransport(app=backend))
    app = create_app(gateway=gw, settings=Settings())

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://agent2.test") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        resp = await client.post(
            "/api/v1/chat/message",
            json={"conversation_id": None, "message": "I'm looking for a 2-bedroom condo in Miami under $900,000"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert set(body.keys()) == {
            "conversation_id",
            "assistant_message",
            "recommendations",
            "lead",
            "appointment",
            "available_slots",
        }
        assert len(body["recommendations"]) == 1
        rec = body["recommendations"][0]
        assert rec["id"] == PROP_1_ID
        assert rec["listing_type"] == "sale"
        assert rec["is_demo"] is True
        # No lead_id existed yet -> Agent 2 does NOT fabricate/duplicate lead scoring
        assert body["lead"] is None
        assert not any(r[0] == "PATCH /api/v1/crm/leads/{id}" for r in state["requests"])


async def test_ai_agent_url_multiturn_loads_conversation_updates_lead_and_books_est_slot():
    backend, state = build_contract_backend()
    gw = Agent1Gateway("http://backend.test", transport=httpx.ASGITransport(app=backend))
    llm = FakeLLM(
        analysis=None,
        compose="Here are the available times for Brickell Bayfront Glass Residence (Demo): 1. Sat, Dec 12 · 9:00 AM - 10:00 AM EST 2. Sat, Dec 12 · 11:00 AM - 12:00 PM EST. Please pick a slot.",
    )
    app = create_app(gateway=gw, llm=llm, settings=Settings())

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://agent2.test") as client:
        # Turn 2: ask for viewing + give timeline -> loads CONV_ID, patches LEAD_ID with normalized timeline, offers real EST slots
        r1 = await client.post(
            "/api/v1/chat/message",
            json={"conversation_id": CONV_ID, "message": "Can I book a viewing? I want to move within 3 months."},
        )
        assert r1.status_code == 200
        b1 = r1.json()
        assert b1["conversation_id"] == CONV_ID
        assert b1["lead"]["lead_id"] == LEAD_ID
        assert b1["lead"]["score"] == 75
        assert b1["lead"]["category"] == "Hot"
        assert b1["lead"]["intent"] == "buy"
        assert b1["lead"]["follow_up_consent"] is False
        assert len(b1["available_slots"]) == 2
        assert b1["available_slots"][0]["display_label"] == "Sat, Dec 12 · 9:00 AM - 10:00 AM EST"

        patch_reqs = [p for name, p in state["requests"] if name == "PATCH /api/v1/crm/leads/{id}"]
        assert patch_reqs[-1]["timeline"] == "1_3_months"
        assert "user_message_count" not in patch_reqs[-1]

        # Simulate Agent 1 persisting conversation extracted_fields between turns, then Turn 3 picks "Saturday 9am" (local EST!)
        state["conversations"][CONV_ID]["extracted_fields"] = {
            "schema_version": 1,
            "preferences": {"lead_intent": "buy", "budget_max": 900000.0, "location": "Miami", "property_type": "condo", "bedrooms": 2, "timeline": "within 3 months"},
            "contact": {},
            "flags": {
                "appointment_stage": "slots_offered",
                "focus_property_id": PROP_1_ID,
                "offered_slots": [
                    {**s, "property_id": PROP_1_ID, "timezone": "America/New_York"}
                    for s in b1["available_slots"]
                ],
                "last_recommendations": [{"id": PROP_1_ID, "title": "Brickell Bayfront Glass Residence (Demo)"}],
                "user_message_count": 2,
            },
        }

        r2 = await client.post(
            "/chat",  # also verify /chat alias for AI_AGENT_URL
            json={"conversation_id": CONV_ID, "message": "Saturday 9am please"},
        )
        assert r2.status_code == 200
        b2 = r2.json()
        assert b2["appointment"] is not None
        assert b2["appointment"]["id"] == APPT_ID
        assert b2["appointment"]["status"] == "confirmed"
        assert "9:00 AM" in b2["assistant_message"]


async def test_ai_agent_url_error_envelopes_404_and_422():
    backend, _ = build_contract_backend()
    gw = Agent1Gateway("http://backend.test", transport=httpx.ASGITransport(app=backend))
    app = create_app(gateway=gw, settings=Settings())

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://agent2.test") as client:
        r_404 = await client.post(
            "/api/v1/chat/message",
            json={"conversation_id": "99999999-9999-9999-9999-999999999999", "message": "hello"},
        )
        assert r_404.status_code == 404
        assert r_404.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"

        r_422 = await client.post(
            "/api/v1/chat/message",
            json={"conversation_id": None, "message": "   "},
        )
        assert r_422.status_code == 422
        assert r_422.json()["error"]["code"] == "VALIDATION_ERROR"



def test_hydrate_memory_preserves_graph_flags_and_overlays_current_backend_fields():
    stored_memory = AssistantMemory(
        preferences=Preferences(lead_intent="buy", location="Miami", budget_max=700000),
        flags=ConversationFlags(contact_asked=True, consent_asked=True, awaiting_consent=True, user_message_count=3),
    ).model_dump(mode="json")
    messages = [
        ChatMessage(role="user", content="first"),
        ChatMessage(role="assistant", content="reply"),
        ChatMessage(role="user", content="second"),
        ChatMessage(role="user", content="third"),
        ChatMessage(role="user", content="fourth"),
    ]
    memory = _hydrate_memory(
        {
            "extracted_fields": {
                "assistant_memory": stored_memory,
                "intent": "buy",
                "preferred_location": "Miami",
                "budget_max": 650000,
                "timeline": "1_3_months",
            },
            "lead": {
                "name": "Sam Example",
                "email": "sam@example.com",
                "phone": None,
                "follow_up_consent": True,
            },
        },
        messages,
    )
    assert memory["preferences"]["budget_max"] == 650000
    assert memory["preferences"]["timeline"] == "1_3_months"
    assert memory["flags"]["contact_asked"] is True
    assert memory["flags"]["awaiting_consent"] is True
    assert memory["flags"]["user_message_count"] == 4
    assert memory["contact"]["email"] == "sam@example.com"
    assert memory["contact"]["follow_up_consent"] is True
