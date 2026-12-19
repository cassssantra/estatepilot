"""Agent 1 backend adapter implementing BackendGateway against the finalized REST API contract.

Supports:
1. HTTP integration against Agent 1's FastAPI `/api/v1/...` endpoints (`base_url` or `BACKEND_API_URL`).
2. Optional in-process `services` delegation when mounted directly inside Agent 1's process.

No duplicate persistence store and no local/duplicate lead-scoring logic live here:
Agent 1 owns PostgreSQL persistence (`conversations`, `messages`, `leads`, `appointments`)
and deterministic lead scoring (`PATCH /api/v1/crm/leads/{lead_id}` / `/api/v1/chat/message`).
"""
from __future__ import annotations

import inspect
import os
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from ..errors import BackendUnavailableError, ConversationNotFoundError
from ..schemas import (
    AppointmentSummary,
    AssistantMemory,
    BookingRequest,
    BookingResult,
    ChatMessage,
    ConversationSnapshot,
    LeadScoreInput,
    LeadSnapshot,
    PaginatedPropertiesResponse,
    PersistRequest,
    PersistResult,
    PropertyDetail,
    PropertyRef,
    SearchCriteria,
    SearchResult,
    Slot,
    SlotQuery,
    normalize_property_type,
    normalize_timeline,
)


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


def _extract_error_code(resp: httpx.Response) -> str | None:
    try:
        body = resp.json()
    except Exception:
        return None
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        code = body["error"].get("code")
        return str(code) if code else None
    return None


def _hydrate_memory(data: dict[str, Any], messages: list[ChatMessage]) -> dict[str, Any] | None:
    """Hydrate assistant state, preserving graph flags and overlaying Agent 1 fields."""
    extracted = data.get("extracted_fields")
    memory = AssistantMemory()

    if isinstance(extracted, dict):
        stored = extracted.get("assistant_memory")
        try:
            if isinstance(stored, dict):
                memory = AssistantMemory.model_validate(stored)
            elif "schema_version" in extracted or "preferences" in extracted:
                memory = AssistantMemory.model_validate(extracted)
        except Exception:
            memory = AssistantMemory()

        # Agent 1's latest qualification extraction is authoritative if it changed
        # during the current turn, even when a previous graph memory is present.
        prefs = memory.preferences
        intent = extracted.get("intent") or extracted.get("lead_intent")
        if intent in ("buy", "rent", "sell", "unknown"):
            prefs.lead_intent = intent
        for field in ("budget_min", "budget_max", "bedrooms", "bathrooms"):
            if extracted.get(field) is not None:
                setattr(prefs, field, extracted[field])
        loc = extracted.get("preferred_location") or extracted.get("location")
        if loc:
            prefs.location = loc
        if extracted.get("property_type"):
            prefs.property_type = normalize_property_type(extracted["property_type"]) or extracted["property_type"]
        if extracted.get("timeline"):
            prefs.timeline = normalize_timeline(extracted["timeline"]) or extracted["timeline"]
        reqs = extracted.get("requirements") or extracted.get("must_haves")
        if isinstance(reqs, list):
            prefs.must_haves = [str(x) for x in reqs if x]

    lead = data.get("lead")
    if isinstance(lead, dict):
        if lead.get("name"):
            memory.contact.name = lead["name"]
        if lead.get("email"):
            memory.contact.email = lead["email"]
        if lead.get("phone"):
            memory.contact.phone = lead["phone"]
        # False means either "not yet consented" or "declined" in Agent 1's
        # lead schema. Only true is enough evidence to restore affirmative consent.
        if lead.get("follow_up_consent") is True:
            memory.contact.follow_up_consent = True

    memory.flags.user_message_count = max(
        memory.flags.user_message_count,
        sum(1 for m in messages if m.role == "user"),
    )
    if not memory.flags.last_recommendations:
        for msg in reversed(messages):
            if msg.role == "assistant" and msg.recommended_property_ids:
                memory.flags.last_recommendations = [
                    PropertyRef(id=pid, title=pid) for pid in msg.recommended_property_ids
                ]
                memory.flags.search_done = True
                break

    return memory.model_dump(mode="json")


def _parse_lead_snapshot(data: dict[str, Any]) -> LeadSnapshot:
    lead_id = data.get("lead_id") or data.get("id")
    intent = data.get("intent") or "unknown"
    if intent not in ("buy", "rent", "sell", "unknown"):
        intent = "unknown"
    category = data.get("category") or "Cold"
    if category not in ("Hot", "Warm", "Cold"):
        category = "Cold"
    return LeadSnapshot(
        lead_id=str(lead_id) if lead_id is not None else None,
        score=int(data.get("score", 0)),
        category=category,
        intent=intent,
        follow_up_consent=bool(data.get("follow_up_consent", False)),
    )


class Agent1Gateway:
    """BackendGateway implementation wired to Agent 1's finalized REST contract (or in-process services)."""

    def __init__(
        self,
        base_url: str | None = None,
        *,
        api_prefix: str = "/api/v1",
        timeout: float = 15.0,
        appointment_timezone: str = "America/New_York",
        transport: httpx.AsyncBaseTransport | None = None,
        session_factory=None,
        services=None,
    ):
        env_url = os.environ.get("BACKEND_API_URL") or os.environ.get("AGENT1_BASE_URL") or ""
        self.base_url = (base_url if base_url is not None else env_url).rstrip("/")
        self.api_prefix = "/" + api_prefix.strip("/") if api_prefix else ""
        self.timeout = timeout
        self.appointment_timezone = appointment_timezone
        self.transport = transport
        self.session_factory = session_factory
        self.services = services

    @staticmethod
    def _auth_headers() -> dict[str, str]:
        """Shared secret that lets this service call the protected /crm/* endpoints."""
        key = os.environ.get("SERVICE_API_KEY", "")
        return {"X-Service-Key": key} if key else {}

    def _service_fn(self, name: str):
        if self.services is None:
            return None
        if isinstance(self.services, dict):
            return self.services.get(name)
        return getattr(self.services, name, None)

    def _url(self, path: str) -> str:
        if not self.base_url:
            raise BackendUnavailableError("BACKEND_API_URL is not configured for Agent1Gateway")
        return f"{self.base_url}{self.api_prefix}{path}"

    async def _request(self, method: str, path: str, *, params: dict[str, Any] | None = None, json: dict[str, Any] | None = None) -> httpx.Response:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        url = self._url(path)
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
                resp = await client.request(method, url, params=clean_params or None, json=json, headers=self._auth_headers())
        except httpx.HTTPError as exc:
            raise BackendUnavailableError(f"Agent 1 backend request failed: {type(exc).__name__}") from None
        if resp.status_code >= 500:
            raise BackendUnavailableError(f"Agent 1 backend returned HTTP {resp.status_code}")
        return resp

    # ------------------------------------------------------------------ 1
    async def load_conversation(self, conversation_id: str) -> ConversationSnapshot:
        if fn := self._service_fn("load_conversation"):
            return await _maybe_await(fn(conversation_id))

        resp = await self._request("GET", f"/crm/conversations/{conversation_id}")
        if resp.status_code == 404:
            raise ConversationNotFoundError(conversation_id)
        if resp.status_code >= 400:
            raise BackendUnavailableError(f"load_conversation failed with HTTP {resp.status_code}")

        data = resp.json()
        raw_messages = data.get("messages") or []
        messages = [
            ChatMessage.model_validate(m)
            for m in raw_messages
            if isinstance(m, dict) and m.get("role") in ("user", "assistant")
        ]
        lead_raw = data.get("lead")
        lead = _parse_lead_snapshot(lead_raw) if isinstance(lead_raw, dict) else None
        lead_id = data.get("lead_id") or (lead.lead_id if lead else None)
        memory = _hydrate_memory(data, messages)
        return ConversationSnapshot(
            conversation_id=str(data.get("id") or conversation_id),
            lead_id=str(lead_id) if lead_id is not None else None,
            messages=messages,
            memory=memory,
            lead=lead,
        )

    # ------------------------------------------------------------------ 2
    async def search_properties(self, criteria: SearchCriteria) -> SearchResult:
        if fn := self._service_fn("search_properties"):
            return await _maybe_await(fn(criteria))

        listing_type = "sale" if criteria.intent == "buy" else ("rent" if criteria.intent == "rent" else None)
        normalized_type = normalize_property_type(criteria.property_type)
        search_terms = [t for t in (criteria.location,) if t]
        if criteria.property_type and normalized_type is None:
            search_terms.append(criteria.property_type)

        page_size = min(max(criteria.limit * 4, 12), 100) if criteria.must_haves else min(max(criteria.limit, 1), 100)
        params: dict[str, Any] = {
            "search": " ".join(search_terms) if search_terms else None,
            "property_type": normalized_type,
            "listing_type": listing_type,
            "status": "available",
            "min_price": criteria.budget_min,
            "max_price": criteria.budget_max,
            "bedrooms": criteria.bedrooms,
            "bathrooms": criteria.bathrooms,
            "page": 1,
            "page_size": page_size,
        }
        resp = await self._request("GET", "/properties", params=params)
        if resp.status_code >= 400:
            raise BackendUnavailableError(f"search_properties failed with HTTP {resp.status_code}")

        page = PaginatedPropertiesResponse.model_validate(resp.json())
        items = list(page.items)
        if criteria.must_haves:
            needles = [m.lower() for m in criteria.must_haves]
            matched = [
                p
                for p in items
                if all(
                    n in " ".join([*p.amenities, p.title or "", p.description or ""]).lower()
                    for n in needles
                )
            ]
            if matched:
                items = matched
        return SearchResult(properties=items[: criteria.limit], total=page.total)

    # ------------------------------------------------------------------ 3
    async def get_property_details(self, property_id: str) -> PropertyDetail | None:
        if fn := self._service_fn("get_property_details"):
            return await _maybe_await(fn(property_id))

        resp = await self._request("GET", f"/properties/{property_id}")
        if resp.status_code == 404:
            return None
        if resp.status_code >= 400:
            raise BackendUnavailableError(f"get_property_details failed with HTTP {resp.status_code}")
        return PropertyDetail.model_validate(resp.json())

    # ------------------------------------------------------------------ 4
    async def refresh_lead_score(self, data: LeadScoreInput) -> LeadSnapshot | None:
        """Delegate scoring exclusively to Agent 1.

        When `lead_id` exists, PATCH `/api/v1/crm/leads/{lead_id}` triggers Agent 1's
        deterministic scoring engine and returns the authoritative score/category.
        When `lead_id` is None (first turn before Agent 1 persists the conversation/lead),
        return None rather than inventing a duplicate local score.
        """
        if fn := self._service_fn("refresh_lead_score"):
            return await _maybe_await(fn(data))

        if not data.lead_id:
            return None

        payload: dict[str, Any] = {"follow_up_consent": bool(data.follow_up_consent)}
        if data.intent and data.intent != "unknown":
            payload["intent"] = data.intent
        for field in ("name", "email", "phone", "budget_min", "budget_max", "preferred_location", "bedrooms"):
            val = getattr(data, field)
            if val is not None:
                payload[field] = val
        if data.requirements:
            payload["requirements"] = list(data.requirements)
        if prop_type := normalize_property_type(data.property_type):
            payload["property_type"] = prop_type
        if timeline := normalize_timeline(data.timeline):
            payload["timeline"] = timeline

        resp = await self._request("PATCH", f"/crm/leads/{data.lead_id}", json=payload)
        if resp.status_code == 404:
            return None
        if resp.status_code >= 400:
            raise BackendUnavailableError(f"refresh_lead_score failed with HTTP {resp.status_code}")
        return _parse_lead_snapshot(resp.json())

    # ------------------------------------------------------------------ 5
    async def get_available_slots(self, query: SlotQuery) -> list[Slot]:
        if fn := self._service_fn("get_available_slots"):
            return await _maybe_await(fn(query))

        tz = ZoneInfo(self.appointment_timezone)
        today = datetime.now(tz).date()
        start_date = today + timedelta(days=1)
        end_date = today + timedelta(days=max(query.days_ahead, 1))
        params: dict[str, Any] = {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "property_id": query.property_id,
        }
        resp = await self._request("GET", "/appointments/available-slots", params=params)
        if resp.status_code >= 400:
            raise BackendUnavailableError(f"get_available_slots failed with HTTP {resp.status_code}")

        body = resp.json()
        resp_tz = body.get("timezone") or self.appointment_timezone
        resp_prop = body.get("property_id") or query.property_id
        slots: list[Slot] = []
        for raw in body.get("slots") or []:
            if not isinstance(raw, dict):
                continue
            slot = Slot.model_validate({**raw, "property_id": resp_prop, "timezone": resp_tz})
            if slot.available:
                slots.append(slot)
        return slots[: query.limit]

    # ------------------------------------------------------------------ 6
    async def book_appointment(self, request: BookingRequest) -> BookingResult:
        if fn := self._service_fn("book_appointment"):
            return await _maybe_await(fn(request))

        payload = {
            "property_id": request.property_id,
            "lead_id": request.lead_id,
            "conversation_id": request.conversation_id,
            "scheduled_start": request.scheduled_start.isoformat(),
            "scheduled_end": request.scheduled_end.isoformat(),
            "visitor_name": request.visitor_name,
            "visitor_email": request.visitor_email,
            "visitor_phone": request.visitor_phone,
            "follow_up_consent": bool(request.follow_up_consent),
            "notes": request.notes,
        }
        resp = await self._request("POST", "/appointments", json=payload)
        if resp.status_code in (200, 201):
            appt = AppointmentSummary.model_validate({**resp.json(), "timezone": self.appointment_timezone})
            return BookingResult(status="confirmed", appointment=appt)
        if resp.status_code == 409:
            return BookingResult(status="conflict", error_code=_extract_error_code(resp) or "APPOINTMENT_CONFLICT")
        if resp.status_code in (400, 404, 422):
            return BookingResult(status="error", error_code=_extract_error_code(resp))
        raise BackendUnavailableError(f"book_appointment failed with HTTP {resp.status_code}")

    # ------------------------------------------------------------------ 7
    async def persist_conversation(self, request: PersistRequest) -> PersistResult:
        """Agent 1 owns conversation/message persistence in PostgreSQL.

        When in-process `services` supplies `persist_conversation`, delegate to it.
        Over HTTP (`AI_AGENT_URL` delegation), do NOT write to any duplicate store:
        Agent 1's `/api/v1/chat/message` handler persists conversations and messages.
        """
        if fn := self._service_fn("persist_conversation"):
            return await _maybe_await(fn(request))

        return PersistResult(
            conversation_id=request.conversation_id or "",
            lead_id=request.lead_id,
        )
