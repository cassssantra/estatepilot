"""Deterministic lead scoring service matching the shared contract."""

from dataclasses import dataclass
from typing import Any

from app.models.lead import Lead
from app.schemas.lead import LeadCategory, ScoreBreakdown


TIMELINE_SCORES: dict[str, int] = {
    "immediate": 25,
    "within_1_month": 25,
    "1_3_months": 22,
    "3_6_months": 15,
    "6_plus_months": 8,
    "exploring": 8,
}


@dataclass(frozen=True)
class LeadScoreResult:
    """Computed deterministic score, breakdown, and category."""

    score: int
    category: LeadCategory
    breakdown: ScoreBreakdown


def classify_lead_score(score: int) -> LeadCategory:
    """Classify 0-100 score into Hot (75-100), Warm (40-74), or Cold (0-39)."""
    if score >= 75:
        return "Hot"
    if score >= 40:
        return "Warm"
    return "Cold"


def calculate_lead_score(
    *,
    intent: str | None,
    budget_min: float | None,
    budget_max: float | None,
    timeline: str | None,
    preferred_location: str | None,
    property_type: str | None,
    bedrooms: int | None,
    requirements: list[str] | None,
    notes: str | None,
    email: str | None,
    phone: str | None,
    follow_up_consent: bool,
    user_message_count: int = 0,
    has_appointment: bool = False,
) -> LeadScoreResult:
    """Compute deterministic 0-100 lead score per shared contract rules.

    Weights:
    - Intent clarity: 20
    - Budget clarity: 20
    - Timeline: 25
    - Requirements completeness: 15
    - Contact details AND explicit follow-up consent: 10
    - Engagement: 10
    """
    intent_score = 20 if intent in {"buy", "rent", "sell"} else 0

    has_budget_min = budget_min is not None and float(budget_min) > 0
    has_budget_max = budget_max is not None and float(budget_max) > 0
    budget_score = 20 if (has_budget_min or has_budget_max) else 0

    normalized_timeline = (timeline or "").strip().lower()
    timeline_score = TIMELINE_SCORES.get(normalized_timeline, 0)

    req_score = 0
    if preferred_location and preferred_location.strip():
        req_score += 5
    if property_type and property_type.strip():
        req_score += 4
    if bedrooms is not None and bedrooms >= 0:
        req_score += 3
    if (requirements and len(requirements) > 0) or (notes and notes.strip()):
        req_score += 3
    req_score = min(req_score, 15)

    has_contact = bool((email and email.strip()) or (phone and phone.strip()))
    # Consent must NEVER be inferred from providing contact details.
    contact_consent_score = 10 if (has_contact and follow_up_consent is True) else 0

    if user_message_count <= 0:
        engagement_score = 0
    elif user_message_count == 1:
        engagement_score = 3
    elif user_message_count == 2:
        engagement_score = 6
    else:
        engagement_score = 8
    if has_appointment:
        engagement_score = min(10, engagement_score + 2)

    total = (
        intent_score
        + budget_score
        + timeline_score
        + req_score
        + contact_consent_score
        + engagement_score
    )
    total = max(0, min(100, total))

    breakdown = ScoreBreakdown(
        intent=intent_score,
        budget=budget_score,
        timeline=timeline_score,
        requirements=req_score,
        contact_consent=contact_consent_score,
        engagement=engagement_score,
    )
    return LeadScoreResult(
        score=total,
        category=classify_lead_score(total),
        breakdown=breakdown,
    )


def apply_lead_score(
    lead: Lead,
    *,
    user_message_count: int = 0,
    has_appointment: bool = False,
) -> LeadScoreResult:
    """Recompute and assign deterministic score, breakdown, and category onto Lead."""
    result = calculate_lead_score(
        intent=lead.intent,
        budget_min=float(lead.budget_min) if lead.budget_min is not None else None,
        budget_max=float(lead.budget_max) if lead.budget_max is not None else None,
        timeline=lead.timeline,
        preferred_location=lead.preferred_location,
        property_type=lead.property_type,
        bedrooms=lead.bedrooms,
        requirements=lead.requirements,
        notes=lead.notes,
        email=lead.email,
        phone=lead.phone,
        follow_up_consent=bool(lead.follow_up_consent),
        user_message_count=user_message_count,
        has_appointment=has_appointment,
    )
    lead.score = result.score
    lead.category = result.category
    lead.score_breakdown = result.breakdown.model_dump()
    return result
