"""Deterministic reply renderer. Used when LLMs are down or when guardrails reject an LLM reply.

By construction it only prints values that came from backend tool results.
"""
from __future__ import annotations

from .extraction import format_slot
from .schemas import PropertySummary, ResponseFacts

QUESTION_TEXT = {
    "intent": "Are you looking to buy, rent, or sell?",
    "location": "Which area or neighbourhood do you prefer?",
    "budget": "What budget range are you working with?",
    "bedrooms_or_type": "How many bedrooms do you need, and do you prefer a condo, house, or something else?",
    "timeline": "What's your ideal timeline for moving?",
    "property_type": "What type of property is it?",
}

SAFE_FALLBACK = (
    "Sorry, I'm having a little trouble right now. Your message is saved, so please try again in a moment. "
    "I can help you explore demo listings or arrange a viewing."
)


def property_line(p: PropertySummary) -> str:
    bits = [p.title]
    if p.price is not None:
        bits[0] += f" — ${p.price:,.0f}"
    if p.bedrooms is not None:
        bits.append(f"{p.bedrooms} bd")
    if p.bathrooms is not None:
        bits.append(f"{p.bathrooms:g} ba")
    if p.area_sqft:
        bits.append(f"{p.area_sqft:,.0f} sqft")
    place = p.locality or p.city
    if place:
        bits.append(place)
    if p.status:
        bits.append(f"status: {p.status}")
    return "• " + " · ".join(bits)


def _criteria_summary(f: ResponseFacts) -> str:
    p = f.preferences
    parts = []
    if p.bedrooms is not None:
        parts.append(f"{p.bedrooms}-bedroom")
    if p.property_type:
        parts.append(p.property_type)
    if p.location:
        parts.append(f"in {p.location}")
    if p.budget_max is not None:
        parts.append(f"under ${p.budget_max:,.0f}")
    return " ".join(parts) or "those criteria"


def render_reply(f: ResponseFacts) -> str:
    out: list[str] = []
    if f.consent_change == "granted":
        out.append("Thanks, I've noted that it's OK for the team to follow up.")
    elif f.consent_change == "declined":
        out.append("No problem, I won't ask about follow-up again.")

    if f.contact_received and f.consent_change is None and f.follow_up_consent is not True and f.contact_request == "none":
        out.append("Thanks, I've noted your details. I'll only treat them as OK for follow-up if you tell me that's fine.")

    if f.first_turn and f.turn_intent in ("unknown", "general"):
        out.append("Hi! I'm the Skyline Realty AI assistant (this is a demo with fictional listings).")

    if f.booking:
        out.append(f"Your viewing is confirmed for {format_slot_obj(f)}. Reference: {f.booking.id}.")
    elif f.appointment_note == "slots_offered" and f.slots:
        who = f" for {f.focus_property_title}" if f.focus_property_title else ""
        lines = "\n".join(f"{i}. {format_slot(s)}" for i, s in enumerate(f.slots, 1))
        out.append(f"Here are the available viewing times{who}:\n{lines}\nReply with the number of the slot you'd like and I'll try to reserve it.")
    elif f.appointment_note == "conflict":
        if f.slots:
            lines = "\n".join(f"{i}. {format_slot(s)}" for i, s in enumerate(f.slots, 1))
            out.append(f"That slot was just taken by someone else. These times are still open:\n{lines}\nWhich would you like?")
        else:
            out.append("That slot was just taken and no other times are open right now. Please check back soon.")
    elif f.appointment_note == "no_slots":
        out.append("I don't see any open viewing times right now. Please check back soon.")
    elif f.appointment_note == "property_unavailable":
        out.append("That property isn't currently available in the system, so I can't arrange a viewing for it. I can show you similar demo listings if you like.")
    elif f.appointment_note == "booking_error":
        out.append("I couldn't complete that booking, so nothing has been reserved. Please try again or pick another time.")
    elif f.appointment_note == "slot_unclear":
        out.append("I wasn't sure which time you meant. Please reply with the slot number from the list above.")
    elif f.appointment_note == "need_property_choice":
        names = ", ".join(p.title for p in f.properties) or "the properties above"
        out.append(f"Which property would you like to view? ({names})")

    if f.search_error:
        out.append("I couldn't reach the listings right now. Please try again shortly.")
    elif f.search_performed:
        if f.properties:
            out.append("Here are demo listings that match what you've told me:\n" + "\n".join(property_line(p) for p in f.properties))
        elif f.no_match:
            out.append(f"I couldn't find a matching demo listing for {_criteria_summary(f)}. Which would you like to adjust: budget, location, property type, or bedrooms?")

    if f.turn_intent == "sell" and not f.appointment_note:
        out.append("Happy to help with selling. I can't value a property here, but I can note your details for the team.")
    elif f.turn_intent in ("unknown", "general") and not (f.search_performed or f.appointment_note or f.questions or f.first_turn):
        out.append("I can help you find a demo listing to buy or rent, or arrange a viewing.")

    if f.questions:
        out.append(" ".join(QUESTION_TEXT[q] for q in f.questions[:2] if q in QUESTION_TEXT))

    if f.contact_request == "contact_and_consent":
        out.append("If you'd like, you can share a name and an email or phone number. This is completely optional. Separately, please tell me whether it's OK for our team to follow up with you.")
    elif f.contact_request == "consent_only":
        out.append("Is it OK for our team to follow up with you using the details you shared? That's entirely your choice.")

    return "\n\n".join(x for x in out if x) or SAFE_FALLBACK


def format_slot_obj(f: ResponseFacts) -> str:
    from .schemas import Slot

    b = f.booking
    assert b is not None
    return format_slot(
        Slot(slot_id="x", scheduled_start=b.scheduled_start, scheduled_end=b.scheduled_end, timezone=b.timezone)
    )
