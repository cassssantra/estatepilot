"""Unit tests for deterministic lead scoring service."""

from app.services.lead_scoring import calculate_lead_score, classify_lead_score


def test_full_score_reaches_100_hot() -> None:
    result = calculate_lead_score(
        intent="buy",
        budget_min=750000,
        budget_max=900000,
        timeline="immediate",
        preferred_location="Brickell",
        property_type="condo",
        bedrooms=2,
        requirements=["bay view"],
        notes=None,
        email="buyer@example.com",
        phone="+1-305-555-0100",
        follow_up_consent=True,
        user_message_count=3,
        has_appointment=True,
    )
    assert result.score == 100
    assert result.category == "Hot"
    assert result.breakdown.intent == 20
    assert result.breakdown.budget == 20
    assert result.breakdown.timeline == 25
    assert result.breakdown.requirements == 15
    assert result.breakdown.contact_consent == 10
    assert result.breakdown.engagement == 10


def test_missing_contact_details_does_not_force_cold() -> None:
    """High-intent qualified buyer without contact details must still score Warm/Hot."""
    result = calculate_lead_score(
        intent="buy",
        budget_min=None,
        budget_max=900000,
        timeline="immediate",
        preferred_location="Brickell",
        property_type="condo",
        bedrooms=2,
        requirements=["pool"],
        notes=None,
        email=None,
        phone=None,
        follow_up_consent=False,
        user_message_count=3,
        has_appointment=False,
    )
    # 20 + 20 + 25 + 15 + 0 + 8 = 88 (Hot)
    assert result.score == 88
    assert result.category == "Hot"
    assert result.breakdown.contact_consent == 0


def test_consent_never_inferred_from_email_or_phone() -> None:
    """Providing email/phone with follow_up_consent=False gives 0 contact_consent points."""
    without_consent = calculate_lead_score(
        intent="buy",
        budget_min=None,
        budget_max=850000,
        timeline="3_6_months",
        preferred_location="Edgewater",
        property_type="condo",
        bedrooms=2,
        requirements=[],
        notes=None,
        email="alex@example.com",
        phone="+1-305-555-0199",
        follow_up_consent=False,
        user_message_count=1,
        has_appointment=False,
    )
    with_consent = calculate_lead_score(
        intent="buy",
        budget_min=None,
        budget_max=850000,
        timeline="3_6_months",
        preferred_location="Edgewater",
        property_type="condo",
        bedrooms=2,
        requirements=[],
        notes=None,
        email="alex@example.com",
        phone="+1-305-555-0199",
        follow_up_consent=True,
        user_message_count=1,
        has_appointment=False,
    )
    assert without_consent.breakdown.contact_consent == 0
    assert with_consent.breakdown.contact_consent == 10
    assert with_consent.score - without_consent.score == 10


def test_consent_true_without_contact_awards_zero_contact_points() -> None:
    result = calculate_lead_score(
        intent="rent",
        budget_min=None,
        budget_max=6000,
        timeline="exploring",
        preferred_location=None,
        property_type=None,
        bedrooms=None,
        requirements=[],
        notes=None,
        email=None,
        phone=None,
        follow_up_consent=True,
        user_message_count=1,
    )
    assert result.breakdown.contact_consent == 0


def test_category_thresholds() -> None:
    assert classify_lead_score(75) == "Hot"
    assert classify_lead_score(100) == "Hot"
    assert classify_lead_score(74) == "Warm"
    assert classify_lead_score(40) == "Warm"
    assert classify_lead_score(39) == "Cold"
    assert classify_lead_score(0) == "Cold"
