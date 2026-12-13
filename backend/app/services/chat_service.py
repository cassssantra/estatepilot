"""Chat conversation service with deterministic qualification, matching, scoring, and optional Agent 2 hook."""

import logging
import re
import uuid
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.models.appointment import Appointment
from app.models.conversation import Conversation
from app.models.lead import Lead
from app.models.message import Message
from app.models.property import Property
from app.schemas.chat import ChatMessageRequest, ChatMessageResponse 
from app.schemas.lead import LeadSummary
from app.schemas.property import PropertySummary
from app.services.appointment_service import get_available_slots, to_appointment_response
from app.services.lead_scoring import apply_lead_score
from app.services.property_service import match_properties_for_criteria

log = logging.getLogger(__name__)


LOCALITIES = [
    "brickell",
    "coconut grove",
    "wynwood",
    "south beach",
    "miami beach",
    "coral gables",
    "edgewater",
    "design district",
    "key biscayne",
    "downtown miami",
    "miami",
]

GREETING_RE = re.compile(
    r"^\s*(?:hi|hello|hey|"
    r"good morning|good afternoon|good evening|"
    r"howdy|greetings)[!.,\s]*$",
    re.IGNORECASE,
)

PROPERTY_TYPES = {
    "condo": "condo",
    "condominium": "condo",
    "penthouse": "penthouse",
    "villa": "villa",
    "townhouse": "townhouse",
    "townhome": "townhouse",
    "single family": "single_family",
    "single-family": "single_family",
    "house": "single_family",
    "apartment": "apartment",
    "commercial": "commercial",
}

AMENITY_KEYWORDS = [
    "ocean view",
    "bay view",
    "waterfront",
    "pool",
    "balcony",
    "terrace",
    "concierge",
    "gym",
    "fitness",
    "parking",
    "dock",
    "rooftop",
    "pet friendly",
]


def _parse_price_token(raw_num: str, suffix: str | None) -> float:
    cleaned = float(raw_num.replace(",", ""))
    if suffix:
        s = suffix.lower()
        if s == "k":
            return cleaned * 1_000
        if s in {"m", "million"}:
            return cleaned * 1_000_000
    return cleaned


def extract_qualification_fields(text: str, existing: dict[str, Any]) -> dict[str, Any]:
    """Deterministically extract buyer/renter preferences without fabricating data."""
    lower = text.lower()
    updated = dict(existing)

    # Intent
    if any(w in lower for w in ("rent", "lease", "rental")):
        updated["intent"] = "rent"
    elif any(w in lower for w in ("sell my", "selling", "list my property")):
        updated["intent"] = "sell"
    elif any(
        w in lower
        for w in ("buy", "looking for", "searching for", "purchase",
                  "interested in", "want a", "want to buy")
    ):
        if updated.get("intent") in (None, "unknown"):
            updated["intent"] = "buy"

    # Bedrooms
    br_match = re.search(r"(\d+)\s*(?:-|\s)?(?:bed|bedroom|br)\b", lower)
    if br_match:
        updated["bedrooms"] = int(br_match.group(1))


    # Budget range: $500,000 to $700,000 / $500k-$700k
    range_match = re.search(
        r"\$?\s*([\d,]+(?:\.\d+)?)\s*(k|m|million)?"
        r"\s*(?:to|-|–|—)\s*"
        r"\$?\s*([\d,]+(?:\.\d+)?)\s*(k|m|million)?\b",
        lower,
    )

    if range_match:
        min_val = _parse_price_token(
            range_match.group(1), range_match.group(2)
        )
        max_val = _parse_price_token(
            range_match.group(3), range_match.group(4)
        )
        updated["budget_min"] = min(min_val, max_val)
        updated["budget_max"] = max(min_val, max_val)
    else:
        max_match = re.search(
            r"(?:under|below|max|up to|less than|budget of|around)"
            r"\s*\$?\s*([\d,]+(?:\.\d+)?)\s*(k|m|million)?\b",
            lower,
        )

        if max_match:
            remaining_text = lower[max_match.end():]
            is_time_period = re.match(
                r"\s*(?:or\s+\d+\s*)?(?:months?|weeks?|years?)\b",
                remaining_text,
            )

            if not is_time_period:
                updated["budget_max"] = _parse_price_token(
                    max_match.group(1), max_match.group(2)
                )
        else:
            dollar_match = re.search(
                r"\$\s*([\d,]+(?:\.\d+)?)\s*(k|m|million)?\b",
                lower,
            )
            if dollar_match:
                val = _parse_price_token(
                    dollar_match.group(1), dollar_match.group(2)
                )
                if val >= 1000:
                    updated["budget_max"] = val


    # Property type
    for keyword, canonical in PROPERTY_TYPES.items():
        if keyword in lower:
            updated["property_type"] = canonical
            break

    # Location
    for loc in LOCALITIES:
        if loc in lower:
            updated["preferred_location"] = loc.title()
            break

    # Timeline
    if any(w in lower for w in (
        "asap", "immediately", "right away",
        "this month", "next month"
    )):
        updated["timeline"] = "immediate"

    elif any(w in lower for w in (
        "under 3 months",
        "within 2 months",
        "within 3 months",
        "in 2 months",
        "in two months",
        "move in 2 months",
        "move in two months",
        "couple months",
        "two months",
        "2 months",
        "1-3 months",
    )):
        updated["timeline"] = "1_3_months"

    elif any(w in lower for w in (
        "under 3 or 4 months",
        "within 3 or 4 months",
        "3 or 4 months",
        "3-4 months",
        "3-6 months",
        "few months",
        "later this year",
    )):
        updated["timeline"] = "3_6_months"

    elif any(w in lower for w in (
        "just looking", "exploring",
        "next year", "6+ months"
    )):
        updated["timeline"] = "exploring"
    else:
        relative_match = re.search(
            r"\b(?:(?:in|within|after|over the next|for the next)\s+)?"
            r"(\d+|a|one|two|couple|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
            r"\s*(days?|weeks?|months?|years?)\b",
            lower,
        )
        if relative_match:
            number_words = {
                "a": 1, "one": 1, "two": 2, "couple": 2, "three": 3,
                "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
                "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
            }
            token = relative_match.group(1)
            amount = number_words.get(token, int(token) if token.isdigit() else 1)
            unit = relative_match.group(2)
            months = (
                amount / 30 if unit.startswith("day")
                else amount / 4.345 if unit.startswith("week")
                else amount if unit.startswith("month")
                else amount * 12
            )
            if months <= 1:
                updated["timeline"] = "immediate"
            elif months <= 3:
                updated["timeline"] = "1_3_months"
            elif months <= 6:
                updated["timeline"] = "3_6_months"
            else:
                updated["timeline"] = "6_plus_months"
    # Requirements / amenities
    reqs = list(updated.get("requirements") or [])
    for kw in AMENITY_KEYWORDS:
        if kw in lower and kw not in reqs:
            reqs.append(kw)
    if reqs:
        updated["requirements"] = reqs

    # Email
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    if email_match:
        updated["email"] = email_match.group(0)

    # Phone
    phone_match = re.search(
        r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}",
        text,
    )
    if phone_match:
        updated["phone"] = phone_match.group(0)

    # Explicit consent only
    if any(
        phrase in lower
        for phrase in (
            "you can contact me",
            "you may contact me",
            "permission to follow up",
            "yes, follow up",
            "yes follow up",
            "feel free to email",
            "feel free to call",
            "opt in",
        )
    ):
        updated["follow_up_consent"] = True

    return updated


def _sync_lead_from_fields(lead: Lead, fields: dict[str, Any]) -> None:
    if fields.get("intent") in {"buy", "rent", "sell"}:
        lead.intent = fields["intent"]
    if fields.get("budget_min") is not None:
        lead.budget_min = fields["budget_min"]
    if fields.get("budget_max") is not None:
        lead.budget_max = fields["budget_max"]
    if fields.get("preferred_location"):
        lead.preferred_location = fields["preferred_location"]
    if fields.get("property_type"):
        lead.property_type = fields["property_type"]
    if fields.get("bedrooms") is not None:
        lead.bedrooms = fields["bedrooms"]
    if fields.get("timeline"):
        lead.timeline = fields["timeline"]
    if fields.get("requirements"):
        lead.requirements = list(fields["requirements"])
    if fields.get("email"):
        lead.email = fields["email"]
    if fields.get("phone"):
        lead.phone = fields["phone"]
    if fields.get("follow_up_consent") is True:
        lead.follow_up_consent = True


def _build_conversation_title(fields: dict[str, Any]) -> str:
    parts: list[str] = []
    if fields.get("bedrooms"):
        parts.append(f"{fields['bedrooms']}BR")
    if fields.get("property_type"):
        parts.append(str(fields["property_type"]).replace("_", " ").title())
    if fields.get("preferred_location"):
        parts.append(f"in {fields['preferred_location']}")
    if fields.get("budget_max"):
        parts.append(f"under ${int(float(fields['budget_max'])):,}")
    return " ".join(parts) if parts else "Skyline Realty Inquiry"


def _format_assistant_reply(
    *,
    matched_properties: list[Property],
    fields: dict[str, Any],
    wants_viewing: bool,
    slots_count: int,
) -> str:
    if not matched_properties:
        criteria_bits = []
        if fields.get("bedrooms"):
            criteria_bits.append(f"{fields['bedrooms']}+ bedrooms")
        if fields.get("property_type"):
            criteria_bits.append(str(fields["property_type"]).replace("_", " "))
        if fields.get("preferred_location"):
            criteria_bits.append(f"in {fields['preferred_location']}")
        if fields.get("budget_max"):
            criteria_bits.append(f"under ${int(float(fields['budget_max'])):,}")
        criteria_desc = " ".join(criteria_bits) if criteria_bits else "your current criteria"
        return (
            f"I searched our Skyline Realty demo inventory and did not find an exact match for "
            f"{criteria_desc}. Would you like to adjust your budget, bedroom count, or neighborhood "
            f"(for example Brickell, Edgewater, Coconut Grove, or Miami Beach)?"
        )

    lines = [
        f"I found {len(matched_properties)} fictional demo listing(s) in Skyline Realty's Miami "
        f"inventory matching your criteria:"
    ]
    for prop in matched_properties:
        price_str = f"${int(float(prop.price)):,}"
        suffix = "/mo" if prop.listing_type == "rent" else ""
        lines.append(
            f"- {prop.title} ({prop.locality}) â€” {price_str}{suffix} Â· "
            f"{prop.bedrooms} bd / {prop.bathrooms:g} ba Â· {prop.area_sqft:,} sq ft"
        )

    if wants_viewing and slots_count > 0:
        lines.append(
            "I also pulled our next available viewing slots below. Select any time slot to "
            "confirm your appointment."
        )
    else:
        missing = []
        if not fields.get("timeline"):
            missing.append("your target move-in or purchase timeline")
        if not fields.get("budget_max") and not fields.get("budget_min"):
            missing.append("your target budget range")
        if not fields.get("preferred_location"):
            missing.append("your preferred Miami neighborhood")
        if missing:
            lines.append(
                f"To narrow this down further, could you share {', '.join(missing)}? "
                "I can also show available viewing slots whenever you'd like to tour."
            )
        else:
            lines.append(
                "Would you like to schedule a private viewing for any of these demo listings?"
            )
    return "\n".join(lines)



def _try_remote_agent(
    *,
    conversation_id: uuid.UUID,
    message: str,
    extracted_fields: dict[str, Any],
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """Optionally call external Agent 2 LangGraph service."""
    settings = get_settings()
    if not settings.AI_AGENT_URL.strip():
        return None

    try:
        with httpx.Client(timeout=settings.AI_AGENT_TIMEOUT_SECONDS) as client:
            resp = client.post(
                settings.AI_AGENT_URL.strip(),
                json={
                    "conversation_id": str(conversation_id),
                    "message": message,
                    "extracted_fields": extracted_fields,
                    "history": history or [],
                },
            )
            if resp.status_code == 200:
                return resp.json()
            log.warning("AI agent returned HTTP %s", resp.status_code)
    except httpx.HTTPError as exc:
        log.warning("AI agent request failed: %s", type(exc).__name__)

    return None




def handle_chat_message(db: Session, payload: ChatMessageRequest) -> ChatMessageResponse:
    """Process a customer chat turn deterministically and persist conversation/lead/messages."""
    conversation: Conversation | None = None

    if payload.conversation_id is not None:
        conversation = db.get(Conversation, payload.conversation_id)
        if conversation is None:
            raise NotFoundError("Conversation", payload.conversation_id)

    if conversation is None:
        lead = Lead(intent="unknown", source="ai_chat", is_demo=True)
        db.add(lead)
        db.flush()

        conversation = Conversation(
            lead_id=lead.id,
            title="Skyline Realty Inquiry",
            channel="web_chat",
            status="active",
            extracted_fields={},
            is_demo=True,
        )
        db.add(conversation)
        db.flush()
    else:
        lead = db.get(Lead, conversation.lead_id) if conversation.lead_id else None
        if lead is None:
            lead = Lead(intent="unknown", source="ai_chat", is_demo=True)
            db.add(lead)
            db.flush()
            conversation.lead_id = lead.id

    user_msg = Message(
        conversation_id=conversation.id,
        role="user",
        content=payload.message.strip(),
        recommended_property_ids=[],
    )
    db.add(user_msg)
    db.flush()

    extracted = extract_qualification_fields(
        payload.message,
        conversation.extracted_fields or {},
    )
    conversation.extracted_fields = extracted
    conversation.title = _build_conversation_title(extracted)
    _sync_lead_from_fields(lead, extracted)

    user_message_count = (
        db.query(Message)
        .filter(
            Message.conversation_id == conversation.id,
            Message.role == "user",
        )
        .count()
    )

    existing_appointment = db.scalars(
        select(Appointment)
        .where(
            Appointment.conversation_id == conversation.id,
            Appointment.status.in_(("pending", "confirmed")),
        )
        .order_by(Appointment.scheduled_start.asc())
    ).first()

    apply_lead_score(
        lead,
        user_message_count=user_message_count,
        has_appointment=existing_appointment is not None,
    )

    listing_type = "rent" if extracted.get("intent") == "rent" else "sale"

    has_property_criteria = (
        extracted.get("intent") in {"buy", "rent", "sell"}
        or any(
            extracted.get(key)
            for key in (
                "budget_min",
                "budget_max",
                "preferred_location",
                "property_type",
                "bedrooms",
                "requirements",
            )
        )
    )

    # Define greeting status BEFORE any conditional branch.
    is_plain_greeting = bool(
        GREETING_RE.fullmatch(payload.message.strip())
    ) and not has_property_criteria

    matched_properties = (
        match_properties_for_criteria(
            db,
            listing_type=listing_type
            if extracted.get("intent") in {"buy", "rent"}
            else None,
            min_price=extracted.get("budget_min"),
            max_price=extracted.get("budget_max"),
            location=extracted.get("preferred_location"),
            property_type=extracted.get("property_type"),
            bedrooms=extracted.get("bedrooms"),
            amenities_keywords=extracted.get("requirements"),
            limit=4,
        )
        if has_property_criteria
        else []
    )

    wants_viewing = any(
        word in payload.message.lower()
        for word in (
            "schedule",
            "viewing",
            "tour",
            "book",
            "appointment",
            "visit",
            "slot",
        )
    )

    available_slots = (
        get_available_slots(db).slots[:6] if wants_viewing else []
    )

    history_rows = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    ).all()

    conversation_history = [
        {
            "role": msg.role,
            "content": msg.content,
            "timestamp": msg.created_at.isoformat() if msg.created_at else None,
            "recommended_property_ids": msg.recommended_property_ids or [],
        }
        for msg in history_rows
        if msg.id != user_msg.id and msg.role in ("user", "assistant")
    ]

    # Greetings are handled locally; do not call Agent 2 for them.
    remote_result = (
        None
        if is_plain_greeting
        else _try_remote_agent(
            conversation_id=conversation.id,
            message=payload.message,
            extracted_fields=extracted,
            history=conversation_history,
        )
    )

    if remote_result and isinstance(remote_result.get("assistant_memory"), dict):
        extracted["assistant_memory"] = remote_result["assistant_memory"]
        conversation.extracted_fields = extracted

    # Plain greetings should never trigger property search responses.
    if is_plain_greeting:
        assistant_text = (
            "Hi! Welcome to Skyline Realty. "
            "Are you looking to buy, rent, or sell a property?"
        )

    # Viewing requests should show available slots, not repeat property listings.
    elif wants_viewing:
        if available_slots:
            assistant_text = (
                "Here are the available viewing slots. "
                "Please select a time to continue with your booking."
            )
        else:
            assistant_text = (
                "There are no available viewing slots right now. "
                "Please try again later."
            )

    # Normal property search response.
    elif matched_properties:
        backend_ids = {str(prop.id) for prop in matched_properties}

        remote_recommendations = (
            remote_result.get("recommendations", [])
            if remote_result
            else []
        )

        remote_ids = {
            str(item.get("id"))
            for item in remote_recommendations
            if isinstance(item, dict) and item.get("id") is not None
        }

        remote_message = (
            remote_result.get("assistant_message")
            if remote_result
            else None
        )

        remote_message_is_generic = (
            isinstance(remote_message, str)
            and remote_message.strip()
            and not re.search(r"\$\s*[\d,]+", remote_message)
            and not any(
                prop.title.lower() in remote_message.lower()
                for prop in matched_properties
            )
        )

        if (
            isinstance(remote_message, str)
            and remote_message.strip()
            and (
                (remote_ids and remote_ids.issubset(backend_ids))
                or (not remote_ids and remote_message_is_generic)
            )
        ):
            assistant_text = remote_message.strip()
        else:
            assistant_text = _format_assistant_reply(
                matched_properties=matched_properties,
                fields=extracted,
                wants_viewing=False,
                slots_count=0,
            )

    # Agent 2 response when deterministic matching has no result.
    elif (
        remote_result
        and isinstance(remote_result.get("assistant_message"), str)
    ):
        assistant_text = remote_result["assistant_message"]

    else:
        assistant_text = _format_assistant_reply(
            matched_properties=[],
            fields=extracted,
            wants_viewing=False,
            slots_count=0,
        )

    rec_ids = [str(prop.id) for prop in matched_properties]

    assistant_msg = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=assistant_text,
        recommended_property_ids=rec_ids,
    )
    db.add(assistant_msg)

    db.commit()
    db.refresh(lead)
    db.refresh(conversation)

    return ChatMessageResponse(
        conversation_id=conversation.id,
        assistant_message=assistant_text,
        recommendations=[
            PropertySummary.model_validate(prop)
            for prop in matched_properties
        ],
        lead=LeadSummary(
            lead_id=lead.id,
            score=lead.score,
            category=lead.category,
            intent=lead.intent,
            follow_up_consent=lead.follow_up_consent,
        ),
        appointment=None,
        available_slots=available_slots,
    )
