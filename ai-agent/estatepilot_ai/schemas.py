"""Typed schemas for the assistant module.

Field names follow the concepts in the SHARED CONTRACT. Agent 1 owns the real
Pydantic schemas; `adapters/agent1_adapter.py` maps between the two. Property
models allow extra fields so backend additions pass through untouched.
"""
from __future__ import annotations

import re
from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

BACKEND_PROPERTY_TYPES = frozenset(
    {"condo", "penthouse", "villa", "townhouse", "single_family", "apartment", "commercial"}
)
BACKEND_TIMELINES = frozenset({"immediate", "1_3_months", "3_6_months", "6_plus_months", "exploring"})
BACKEND_LISTING_TYPES = frozenset({"sale", "rent"})
BACKEND_PROPERTY_STATUSES = frozenset({"available", "under_offer", "sold", "rented", "off_market"})


def normalize_property_type(value: str | None) -> str | None:
    """Map visitor/internal property type strings onto Agent 1's property_type enum."""
    if not value:
        return None
    v = value.strip().lower().replace("-", "_").replace(" ", "_")
    mapping = {
        "condominium": "condo",
        "condo": "condo",
        "penthouse": "penthouse",
        "villa": "villa",
        "townhouse": "townhouse",
        "townhome": "townhouse",
        "single_family": "single_family",
        "house": "single_family",
        "home": "single_family",
        "apartment": "apartment",
        "flat": "apartment",
        "commercial": "commercial",
        "office": "commercial",
        "retail": "commercial",
    }
    mapped = mapping.get(v, v)
    return mapped if mapped in BACKEND_PROPERTY_TYPES else None


def normalize_timeline(value: str | None) -> str | None:
    """Map free-text timeline phrases onto Agent 1's Lead.timeline enum."""
    if not value:
        return None
    v = value.strip().lower()
    if v in BACKEND_TIMELINES:
        return v
    if any(k in v for k in ("asap", "as soon as possible", "immediately", "right away", "this week", "this month")):
        return "immediate"
    if any(k in v for k in ("exploring", "just browsing", "just looking", "no rush", "not in a hurry", "not sure")):
        return "exploring"
    if any(k in v for k in ("next week", "1 month", "one month", "a month")):
        return "immediate"
    if any(k in v for k in ("next month", "2 months", "two months", "3 months", "three months", "next quarter", "1_3", "1-3")):
        return "1_3_months"
    if any(k in v for k in ("4 months", "four months", "6 months", "six months", "3_6", "3-6")):
        return "3_6_months"
    if any(k in v for k in ("9 months", "nine months", "12 months", "twelve months", "year", "6_plus", "6+")):
        return "6_plus_months"

    # Handle natural relative dates such as "after 90 days" or "in 4 months".
    number_words = {
        "a": 1, "one": 1, "two": 2, "couple": 2, "three": 3,
        "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
        "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    }
    match = re.search(
        r"\b(?:(?:in|within|after|over the next|for the next)\s+)?"
        r"(\d+|a|one|two|couple|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
        r"\s*(days?|weeks?|months?|years?)\b",
        v,
    )
    if match:
        amount = number_words.get(match.group(1), None)
        if amount is None:
            amount = int(match.group(1))
        unit = match.group(2)
        months = amount / 30 if unit.startswith("day") else amount / 4.345 if unit.startswith("week") else amount if unit.startswith("month") else amount * 12
        if months <= 1:
            return "immediate"
        if months <= 3:
            return "1_3_months"
        if months <= 6:
            return "3_6_months"
        return "6_plus_months"
    return None


def _coerce_uuid_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


# --------------------------------------------------------------------------- #
# Public service input / output & Agent 1 HTTP contract models
# --------------------------------------------------------------------------- #
class ChatTurnInput(BaseModel):
    conversation_id: str | None = None
    message: str
    # Optional UI/delegation extensions (backward-compatible with existing tests):
    selected_slot_id: str | None = None
    property_id: str | None = None
    # Optional inline context if Agent 1 pre-loaded conversation/lead before calling AI_AGENT_URL:
    lead_id: str | None = None
    history: list["ChatMessage"] | None = None
    extracted_fields: dict[str, Any] | None = None
    lead: "LeadSnapshot | None" = None

    @field_validator("conversation_id", "property_id", "lead_id", mode="before")
    @classmethod
    def _str_id(cls, v: Any) -> str | None:
        return _coerce_uuid_str(v)


class PropertySummary(BaseModel):
    """A property matching Agent 1's PropertyResponse (never LLM-authored)."""

    model_config = ConfigDict(extra="allow")

    id: str
    title: str
    description: str | None = None
    price: float | None = None
    property_type: str | None = None
    listing_type: str = "sale"
    bedrooms: int | None = None
    bathrooms: float | None = None
    area_sqft: int | float | None = None
    city: str | None = None
    locality: str | None = None
    address: str | None = None
    amenities: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    status: str | None = None
    is_featured: bool = False
    is_demo: bool = True
    demo_disclaimer: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("id", mode="before")
    @classmethod
    def _coerce_id(cls, v: Any) -> str:
        return str(v)


PropertyDetail = PropertySummary


class PropertyRecommendation(BaseModel):
    """Exact property shape inside POST /api/v1/chat/message `recommendations`."""

    id: str
    title: str
    price: float | None = None
    property_type: str | None = None
    listing_type: str = "sale"
    bedrooms: int | None = None
    bathrooms: float | None = None
    area_sqft: int | None = None
    city: str | None = None
    locality: str | None = None
    address: str | None = None
    image_urls: list[str] = Field(default_factory=list)
    status: str | None = None
    is_demo: bool = True

    @classmethod
    def from_property(cls, p: PropertySummary) -> "PropertyRecommendation":
        return cls(
            id=str(p.id),
            title=p.title,
            price=p.price,
            property_type=p.property_type,
            listing_type=p.listing_type,
            bedrooms=p.bedrooms,
            bathrooms=p.bathrooms,
            area_sqft=int(p.area_sqft) if p.area_sqft is not None else None,
            city=p.city,
            locality=p.locality,
            address=p.address,
            image_urls=list(p.image_urls),
            status=p.status,
            is_demo=p.is_demo,
        )


class LeadSnapshot(BaseModel):
    lead_id: str | None = None
    score: int
    category: Literal["Hot", "Warm", "Cold"]
    intent: Literal["buy", "rent", "sell", "unknown"] = "unknown"
    follow_up_consent: bool = False

    @field_validator("lead_id", mode="before")
    @classmethod
    def _coerce_lead_id(cls, v: Any) -> str | None:
        return _coerce_uuid_str(v)


class Slot(BaseModel):
    """Viewing slot aligned with Agent 1's `scheduled_start`/`scheduled_end`/`display_label`/`available`."""

    model_config = ConfigDict(extra="allow")

    scheduled_start: datetime
    scheduled_end: datetime
    display_label: str | None = None
    available: bool = True
    property_id: str | None = None
    slot_id: str = ""
    timezone: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _accept_legacy_keys(cls, data: Any) -> Any:
        if isinstance(data, dict):
            d = dict(data)
            if "scheduled_start" not in d and "start" in d:
                d["scheduled_start"] = d["start"]
            if "scheduled_end" not in d and "end" in d:
                d["scheduled_end"] = d["end"]
            if not d.get("slot_id") and d.get("scheduled_start") is not None:
                s = d["scheduled_start"]
                d["slot_id"] = s.isoformat() if isinstance(s, datetime) else str(s)
            return d
        return data

    @property
    def start(self) -> datetime:
        return self.scheduled_start

    @property
    def end(self) -> datetime:
        return self.scheduled_end


class AvailableSlotResponse(BaseModel):
    """Exact slot shape returned in Agent 1's `available_slots` arrays."""

    scheduled_start: datetime
    scheduled_end: datetime
    display_label: str
    available: bool = True

    @classmethod
    def from_slot(cls, slot: Slot) -> "AvailableSlotResponse":
        from .extraction import format_slot

        return cls(
            scheduled_start=slot.scheduled_start,
            scheduled_end=slot.scheduled_end,
            display_label=slot.display_label or format_slot(slot),
            available=slot.available,
        )


class AppointmentSummary(BaseModel):
    """Appointment aligned with Agent 1's AppointmentResponse."""

    model_config = ConfigDict(extra="allow")

    id: str
    lead_id: str | None = None
    conversation_id: str | None = None
    property_id: str | None = None
    scheduled_start: datetime
    scheduled_end: datetime
    visitor_name: str | None = None
    visitor_email: str | None = None
    visitor_phone: str | None = None
    notes: str | None = None
    status: str
    is_demo: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None
    timezone: str | None = Field(default=None, exclude=True)

    @model_validator(mode="before")
    @classmethod
    def _accept_legacy_keys(cls, data: Any) -> Any:
        if isinstance(data, dict):
            d = dict(data)
            if "scheduled_start" not in d and "start" in d:
                d["scheduled_start"] = d["start"]
            if "scheduled_end" not in d and "end" in d:
                d["scheduled_end"] = d["end"]
            return d
        return data

    @field_validator("id", mode="before")
    @classmethod
    def _coerce_id(cls, v: Any) -> str:
        return str(v)

    @field_validator("lead_id", "conversation_id", "property_id", mode="before")
    @classmethod
    def _coerce_opt_ids(cls, v: Any) -> str | None:
        return _coerce_uuid_str(v)

    @property
    def start(self) -> datetime:
        return self.scheduled_start

    @property
    def end(self) -> datetime:
        return self.scheduled_end


class ChatMessageRequest(BaseModel):
    """Exact Agent 1 POST /api/v1/chat/message request (plus optional context passthrough)."""

    conversation_id: str | None = None
    message: str
    selected_slot_id: str | None = None
    property_id: str | None = None
    lead_id: str | None = None
    history: list["ChatMessage"] | None = None
    extracted_fields: dict[str, Any] | None = None
    lead: LeadSnapshot | None = None

    @field_validator("conversation_id", "property_id", "lead_id", mode="before")
    @classmethod
    def _coerce_ids(cls, v: Any) -> str | None:
        return _coerce_uuid_str(v)


class ChatMessageResponse(BaseModel):
    """Agent 1 chat response plus a private service-to-service memory extension."""

    conversation_id: str | None = None
    assistant_message: str
    recommendations: list[PropertyRecommendation] = Field(default_factory=list)
    lead: LeadSnapshot | None = None
    appointment: AppointmentSummary | None = None
    available_slots: list[AvailableSlotResponse] = Field(default_factory=list)
    # Agent 1 consumes and stores this field; its public chat schema omits it.
    assistant_memory: dict[str, Any] | None = None


class ChatTurnOutput(BaseModel):
    conversation_id: str | None
    assistant_message: str
    recommendations: list[PropertySummary] = Field(default_factory=list)
    lead: LeadSnapshot | None = None
    appointment: AppointmentSummary | None = None  # only set when backend persisted it
    available_slots: list[Slot] = Field(default_factory=list)
    assistant_memory: dict[str, Any] | None = None
    degraded: bool = False  # True when an LLM/backend problem forced a fallback path
    error_code: str | None = None

    def to_contract_response(self) -> ChatMessageResponse:
        return ChatMessageResponse(
            conversation_id=self.conversation_id,
            assistant_message=self.assistant_message,
            recommendations=[PropertyRecommendation.from_property(p) for p in self.recommendations],
            lead=self.lead,
            appointment=self.appointment,
            available_slots=[AvailableSlotResponse.from_slot(s) for s in self.available_slots],
            assistant_memory=self.assistant_memory,
        )


# --------------------------------------------------------------------------- #
# Conversation / persistence models
# --------------------------------------------------------------------------- #
class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime | None = None
    recommended_property_ids: list[str] = Field(default_factory=list)

    @field_validator("recommended_property_ids", mode="before")
    @classmethod
    def _coerce_rec_ids(cls, v: Any) -> list[str]:
        if not v:
            return []
        return [str(x) for x in v]


class Intent(str, Enum):
    BUY = "buy"
    RENT = "rent"
    SELL = "sell"
    GENERAL = "general"
    APPOINTMENT = "appointment"
    UNKNOWN = "unknown"


_MONEY_RE = re.compile(r"^\s*\$?\s*(\d[\d,]*(?:\.\d+)?)\s*(k|mm|m|million|thousand)?\s*$", re.I)


def parse_money_text(text: str) -> float | None:
    m = _MONEY_RE.match(text)
    if not m:
        return None
    value = float(m.group(1).replace(",", ""))
    suffix = (m.group(2) or "").lower()
    if suffix in ("k", "thousand"):
        value *= 1_000
    elif suffix in ("m", "mm", "million"):
        value *= 1_000_000
    return value


class Preferences(BaseModel):
    """Structured qualification preferences (LLM-extracted or heuristic)."""

    lead_intent: Literal["buy", "rent", "sell", "unknown"] = "unknown"
    budget_min: float | None = Field(default=None, ge=0, le=1e10)
    budget_max: float | None = Field(default=None, ge=0, le=1e10)
    location: str | None = None
    property_type: str | None = None
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    bathrooms: float | None = Field(default=None, ge=0, le=20)
    must_haves: list[str] = Field(default_factory=list)
    timeline: str | None = None

    @field_validator("budget_min", "budget_max", mode="before")
    @classmethod
    def _coerce_money(cls, v: Any) -> Any:
        if isinstance(v, str):
            parsed = parse_money_text(v)
            return parsed  # None if unparseable -> field simply unset
        return v

    @field_validator("location", "property_type", "timeline", mode="before")
    @classmethod
    def _clean_str(cls, v: Any) -> Any:
        if v is None:
            return None
        if not isinstance(v, str):
            return str(v)[:80] or None
        v = v.strip()[:80]
        return v or None

    @field_validator("must_haves", mode="before")
    @classmethod
    def _clean_list(cls, v: Any) -> Any:
        if v is None:
            return []
        if isinstance(v, str):
            v = [v]
        return [str(x).strip()[:60] for x in v if str(x).strip()][:12]

    @field_validator("lead_intent", mode="before")
    @classmethod
    def _clean_intent(cls, v: Any) -> Any:
        v = str(v or "unknown").strip().lower()
        return v if v in ("buy", "rent", "sell", "unknown") else "unknown"

    @model_validator(mode="after")
    def _order_budget(self) -> "Preferences":
        if self.budget_min is not None and self.budget_max is not None and self.budget_min > self.budget_max:
            self.budget_min = None
        return self

    def criteria_key(self) -> tuple:
        """Fields that affect property search (used for change detection)."""
        return (
            self.budget_min,
            self.budget_max,
            (self.location or "").lower(),
            (self.property_type or "").lower(),
            self.bedrooms,
            self.bathrooms,
            tuple(sorted(m.lower() for m in self.must_haves)),
        )

    def has_search_criteria(self) -> bool:
        return any(
            [
                self.budget_min is not None,
                self.budget_max is not None,
                self.location,
                self.property_type,
                self.bedrooms is not None,
                self.bathrooms is not None,
                self.must_haves,
            ]
        )

    def merged_with(self, new: "Preferences") -> "Preferences":
        data = self.model_dump()
        for key, value in new.model_dump().items():
            if key == "must_haves":
                data[key] = list(dict.fromkeys([*self.must_haves, *new.must_haves]))[:12]
            elif key == "lead_intent":
                if value != "unknown":
                    data[key] = value
            elif value is not None:
                data[key] = value
        return Preferences(**data)


class MessageAnalysis(BaseModel):
    """What we need from the LLM (or heuristics) about one visitor message."""

    intent: Intent = Intent.UNKNOWN
    preferences: Preferences = Field(default_factory=Preferences)
    wants_properties: bool = False

    @field_validator("intent", mode="before")
    @classmethod
    def _clean_intent(cls, v: Any) -> Any:
        if isinstance(v, str):
            v = v.strip().lower()
            if v not in {i.value for i in Intent}:
                return Intent.UNKNOWN
        return v


class ContactInfo(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    # None = not decided, True = explicit yes, False = explicit no.
    follow_up_consent: bool | None = None

    def has_details(self) -> bool:
        return bool(self.name or self.email or self.phone)


class PropertyRef(BaseModel):
    id: str
    title: str


class ConversationFlags(BaseModel):
    consent_asked: bool = False
    awaiting_consent: bool = False
    contact_asked: bool = False
    search_done: bool = False
    appointment_stage: Literal["none", "slots_offered"] = "none"
    offered_slots: list[Slot] = Field(default_factory=list)
    focus_property_id: str | None = None
    last_recommendations: list[PropertyRef] = Field(default_factory=list)
    user_message_count: int = 0


class AssistantMemory(BaseModel):
    """Everything the assistant must remember between turns (stored by backend as JSON)."""

    schema_version: int = 1
    preferences: Preferences = Field(default_factory=Preferences)
    contact: ContactInfo = Field(default_factory=ContactInfo)
    flags: ConversationFlags = Field(default_factory=ConversationFlags)


# --------------------------------------------------------------------------- #
# Backend tool I/O (see gateway.py)
# --------------------------------------------------------------------------- #
class SearchCriteria(BaseModel):
    intent: Literal["buy", "rent", "unknown"] = "unknown"
    budget_min: float | None = None
    budget_max: float | None = None
    location: str | None = None
    property_type: str | None = None
    bedrooms: int | None = None
    bathrooms: float | None = None
    must_haves: list[str] = Field(default_factory=list)
    limit: int = 3


class SearchResult(BaseModel):
    properties: list[PropertySummary] = Field(default_factory=list)
    total: int | None = None


class LeadScoreInput(BaseModel):
    lead_id: str | None = None
    conversation_id: str | None = None
    intent: Literal["buy", "rent", "sell", "unknown"] = "unknown"
    budget_min: float | None = None
    budget_max: float | None = None
    preferred_location: str | None = None
    property_type: str | None = None
    bedrooms: int | None = None
    timeline: str | None = None
    requirements: list[str] = Field(default_factory=list)
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    follow_up_consent: bool = False
    user_message_count: int = 0  # raw engagement signal; backend computes the score


class SlotQuery(BaseModel):
    property_id: str | None = None
    days_ahead: int = 14
    limit: int = 5


class BookingRequest(BaseModel):
    conversation_id: str | None = None
    lead_id: str | None = None
    property_id: str | None = None
    slot_id: str | None = None
    scheduled_start: datetime
    scheduled_end: datetime
    visitor_name: str | None = None
    visitor_email: str | None = None
    visitor_phone: str | None = None
    follow_up_consent: bool = False
    notes: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _accept_legacy_keys(cls, data: Any) -> Any:
        if isinstance(data, dict):
            d = dict(data)
            if "scheduled_start" not in d and "start" in d:
                d["scheduled_start"] = d["start"]
            if "scheduled_end" not in d and "end" in d:
                d["scheduled_end"] = d["end"]
            return d
        return data

    @property
    def start(self) -> datetime:
        return self.scheduled_start

    @property
    def end(self) -> datetime:
        return self.scheduled_end


class BookingResult(BaseModel):
    status: Literal["confirmed", "conflict", "error"]
    appointment: AppointmentSummary | None = None  # present only when confirmed
    error_code: str | None = None


class PersistRequest(BaseModel):
    conversation_id: str | None
    lead_id: str | None
    new_messages: list[ChatMessage]
    memory: dict[str, Any]  # AssistantMemory / extracted_fields as JSON
    qualification: dict[str, Any]  # extracted qualification fields for CRM display


class PersistResult(BaseModel):
    conversation_id: str
    lead_id: str | None = None


class ConversationSnapshot(BaseModel):
    conversation_id: str
    lead_id: str | None = None
    messages: list[ChatMessage] = Field(default_factory=list)
    memory: dict[str, Any] | None = None
    lead: LeadSnapshot | None = None


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class PaginatedPropertiesResponse(BaseModel):
    items: list[PropertySummary] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 12
    total_pages: int = 0


# --------------------------------------------------------------------------- #
# Facts handed to the response composer (LLM or template)
# --------------------------------------------------------------------------- #
class ResponseFacts(BaseModel):
    first_turn: bool = False
    turn_intent: str = "unknown"
    lead_intent: str = "unknown"
    preferences: Preferences = Field(default_factory=Preferences)
    search_performed: bool = False
    search_error: bool = False
    properties: list[PropertySummary] = Field(default_factory=list)
    no_match: bool = False
    appointment_note: str | None = None  # slots_offered|no_slots|conflict|booking_error|property_unavailable|need_property_choice|slot_unclear
    slots: list[Slot] = Field(default_factory=list)
    booking: AppointmentSummary | None = None
    focus_property_title: str | None = None
    questions: list[str] = Field(default_factory=list)  # keys, see templates.QUESTION_TEXT
    contact_request: Literal["none", "consent_only", "contact_and_consent"] = "none"
    consent_change: Literal["granted", "declined"] | None = None
    contact_received: bool = False  # visitor shared details this turn (NOT consent)
    follow_up_consent: bool | None = None
