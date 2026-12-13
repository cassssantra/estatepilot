"""TEST DOUBLES ONLY. Not production inventory.

FakeGateway holds a tiny in-memory set of obviously fictional properties so tests and
sample flows can run without Agent 1's backend. Production code never imports this.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from .errors import ConversationNotFoundError
from .providers import AllProvidersFailedError, LLMMessage
from .providers.router import LLMResult
from .schemas import (
    AppointmentSummary, BookingRequest, BookingResult, ConversationSnapshot, LeadScoreInput, LeadSnapshot,
    MessageAnalysis, PersistRequest, PersistResult, PropertySummary, SearchCriteria, SearchResult, Slot, SlotQuery,
)

DEMO_PROPERTIES = [
    PropertySummary(id="prop-1", title="Demo Bayview Condo", price=785000, property_type="condo", bedrooms=2, bathrooms=2,
                    area_sqft=1150, city="Miami", locality="Brickell", status="available"),
    PropertySummary(id="prop-2", title="Demo Palm Residence", price=870000, property_type="condo", bedrooms=2, bathrooms=2.5,
                    area_sqft=1320, city="Miami", locality="Edgewater", status="available"),
    PropertySummary(id="prop-3", title="Demo Coral Villa", price=2400000, property_type="villa", bedrooms=5, bathrooms=5,
                    area_sqft=4200, city="Miami", locality="Coconut Grove", status="available"),
    PropertySummary(id="prop-4", title="Demo Sold Loft", price=640000, property_type="loft", bedrooms=1, bathrooms=1,
                    area_sqft=900, city="Miami", locality="Wynwood", status="sold"),
]


class FakeGateway:
    def __init__(self, properties=None, slots: int = 3, score: tuple[int, str] = (77, "Hot")):
        self.properties = list(DEMO_PROPERTIES if properties is None else properties)
        base = datetime(2030, 1, 7, 10, 0, tzinfo=timezone.utc)  # a Monday
        self.slots = [Slot(slot_id=f"slot-{i+1}", start=base + timedelta(hours=2 * i), end=base + timedelta(hours=2 * i + 1)) for i in range(slots)]
        self.taken: set[str] = set()
        self.fixed_score = score
        self.conversations: dict[str, dict[str, Any]] = {}
        self.score_calls: list[LeadScoreInput] = []
        self.search_calls: list[SearchCriteria] = []
        self.book_calls: list[BookingRequest] = []
        self.persist_calls: list[PersistRequest] = []
        self.fail_persist = False

    async def load_conversation(self, conversation_id):
        c = self.conversations.get(conversation_id)
        if not c:
            raise ConversationNotFoundError(conversation_id)
        return ConversationSnapshot(conversation_id=conversation_id, lead_id=c.get("lead_id"), messages=c["messages"], memory=c["memory"])

    async def search_properties(self, criteria):
        self.search_calls.append(criteria)
        out = []
        for p in self.properties:
            if criteria.budget_max is not None and (p.price or 0) > criteria.budget_max:
                continue
            if criteria.budget_min is not None and (p.price or 0) < criteria.budget_min:
                continue
            if criteria.bedrooms is not None and p.bedrooms != criteria.bedrooms:
                continue
            if criteria.property_type and p.property_type != criteria.property_type:
                continue
            if criteria.location and criteria.location.lower() not in f"{p.city} {p.locality}".lower():
                continue
            out.append(p)
        return SearchResult(properties=out[: criteria.limit], total=len(out))

    async def get_property_details(self, property_id):
        return next((p for p in self.properties if p.id == property_id), None)

    async def refresh_lead_score(self, data):
        self.score_calls.append(data)
        return LeadSnapshot(
            lead_id="lead-1",
            score=self.fixed_score[0],
            category=self.fixed_score[1],
            intent=data.intent,
            follow_up_consent=data.follow_up_consent,
        )

    async def get_available_slots(self, query):
        return [s for s in self.slots if s.slot_id not in self.taken][: query.limit]

    async def book_appointment(self, request):
        self.book_calls.append(request)
        if request.slot_id in self.taken or request.slot_id not in {s.slot_id for s in self.slots}:
            return BookingResult(status="conflict")
        self.taken.add(request.slot_id)
        return BookingResult(status="confirmed", appointment=AppointmentSummary(
            id="appt-1", property_id=request.property_id, scheduled_start=request.scheduled_start,
            scheduled_end=request.scheduled_end, status="confirmed", visitor_name=request.visitor_name,
            visitor_email=request.visitor_email, visitor_phone=request.visitor_phone,
            lead_id=request.lead_id, conversation_id=request.conversation_id))

    async def persist_conversation(self, request):
        self.persist_calls.append(request)
        if self.fail_persist:
            raise RuntimeError("db down")
        cid = request.conversation_id or f"conv-{len(self.conversations) + 1}"
        c = self.conversations.setdefault(cid, {"messages": [], "memory": None, "lead_id": None})
        c["messages"].extend(request.new_messages)
        c["memory"] = request.memory
        c["lead_id"] = request.lead_id
        return PersistResult(conversation_id=cid, lead_id=request.lead_id)


class FakeLLM:
    """Scripted LLMClient. `analysis` / `compose` may be a value, a callable(messages), or an exception."""

    def __init__(self, analysis: Any = None, compose: Any = None, fail: bool = False):
        self.analysis, self.compose, self.fail = analysis, compose, fail
        self.compose_calls = 0

    async def generate_model(self, messages: list[LLMMessage], model_cls, *, max_tokens: int = 500):
        if self.fail:
            raise AllProvidersFailedError([("groq", "timeout"), ("gemini", "rate_limit")])
        a = self.analysis(messages) if callable(self.analysis) else self.analysis
        if a is None:  # behave like a competent LLM: extract from the latest message
            import json
            from .extraction import heuristic_analyze
            a = heuristic_analyze(json.loads(messages[-1].content)["latest_message"])
        return a, "fake"

    async def generate_text(self, messages, *, temperature: float = 0.4, max_tokens: int = 500):
        self.compose_calls += 1
        if self.fail or self.compose is None:
            raise AllProvidersFailedError([("groq", "timeout")])
        text = self.compose(messages) if callable(self.compose) else self.compose
        return LLMResult(text=text, provider="fake")
