"""Idempotent demo data seeder for Skyline Realty (Miami) showcase."""

from datetime import datetime, time, timedelta, timezone
import sys
import uuid
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.models.appointment import Appointment
from app.models.conversation import Conversation
from app.models.lead import Lead
from app.models.message import Message
from app.models.property import Property
from app.services.lead_scoring import apply_lead_score


DEMO_DISCLAIMER = "Fictional demo listing for Skyline Realty showcase only."


def seed_demo_data(db: Session, *, reset: bool = False) -> dict[str, int]:
    """Populate database with clearly labeled fictional Miami demo records."""
    if reset:
        db.query(Appointment).delete()
        db.query(Message).delete()
        db.query(Conversation).delete()
        db.query(Lead).delete()
        db.query(Property).delete()
        db.commit()

    existing_props = db.scalar(select(func.count(Property.id))) or 0
    if existing_props > 0:
        return {
            "properties": existing_props,
            "leads": db.scalar(select(func.count(Lead.id))) or 0,
            "conversations": db.scalar(select(func.count(Conversation.id))) or 0,
            "appointments": db.scalar(select(func.count(Appointment.id))) or 0,
        }

    properties = [
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111101"),
            title="Brickell Bayfront Glass Residence (Demo)",
            description=(
                "Fictional demo listing: Floor-to-ceiling Biscayne Bay views, wraparound "
                "terrace, Italian kitchen cabinetry, and private concierge access in Brickell."
            ),
            price=845000.00,
            property_type="condo",
            listing_type="sale",
            bedrooms=2,
            bathrooms=2.0,
            area_sqft=1340,
            city="Miami",
            locality="Brickell",
            address="1450 Demo Brickell Bay Dr, Unit 2402, Miami, FL 33131",
            amenities=["Bay View", "Private Balcony", "Concierge", "Infinity Pool", "Fitness Center"],
            image_urls=["/assets/demo/brickell-bayfront-1.jpg", "/assets/demo/brickell-bayfront-2.jpg"],
            status="available",
            is_featured=True,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111102"),
            title="Edgewater Biscayne Tower Suite (Demo)",
            description=(
                "Fictional demo listing: Sun-drenched corner 2-bedroom condo in Edgewater "
                "steps from bayfront parks, featuring smart-home lighting and resort pool deck."
            ),
            price=785000.00,
            property_type="condo",
            listing_type="sale",
            bedrooms=2,
            bathrooms=2.5,
            area_sqft=1285,
            city="Miami",
            locality="Edgewater",
            address="2800 Demo Biscayne Blvd, Unit 1805, Miami, FL 33137",
            amenities=["Bay View", "Pool", "Gym", "Valet Parking", "Pet Friendly"],
            image_urls=["/assets/demo/edgewater-suite-1.jpg"],
            status="available",
            is_featured=True,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111103"),
            title="Wynwood Arts Loft Residence (Demo)",
            description=(
                "Fictional demo listing: Double-height architectural condo in Wynwood with "
                "exposed concrete columns, rooftop lounge, and EV-ready garage parking."
            ),
            price=675000.00,
            property_type="condo",
            listing_type="sale",
            bedrooms=2,
            bathrooms=2.0,
            area_sqft=1190,
            city="Miami",
            locality="Wynwood",
            address="245 Demo NW 26th St, Unit 604, Miami, FL 33127",
            amenities=["Rooftop", "Parking", "Gym", "Balcony"],
            image_urls=["/assets/demo/wynwood-loft-1.jpg"],
            status="available",
            is_featured=False,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111104"),
            title="South Beach Oceanfront Sky Penthouse (Demo)",
            description=(
                "Fictional demo listing: Ultra-luxury duplex penthouse overlooking the Atlantic "
                "with private plunge pool, summer kitchen, and dedicated elevator foyer."
            ),
            price=3450000.00,
            property_type="penthouse",
            listing_type="sale",
            bedrooms=4,
            bathrooms=4.5,
            area_sqft=3680,
            city="Miami Beach",
            locality="South Beach",
            address="120 Demo Ocean Dr, PH-A, Miami Beach, FL 33139",
            amenities=["Ocean View", "Private Pool", "Terrace", "Concierge", "Valet Parking"],
            image_urls=["/assets/demo/south-beach-ph-1.jpg"],
            status="available",
            is_featured=True,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111105"),
            title="Coconut Grove Canopy Modern Villa (Demo)",
            description=(
                "Fictional demo listing: Tropical minimalist villa surrounded by mature oaks, "
                "featuring saltwater lap pool, guest casita, and floor-to-ceiling glass sliders."
            ),
            price=2680000.00,
            property_type="villa",
            listing_type="sale",
            bedrooms=4,
            bathrooms=4.0,
            area_sqft=3420,
            city="Miami",
            locality="Coconut Grove",
            address="3410 Demo Oak Ave, Miami, FL 33133",
            amenities=["Pool", "Garden", "Smart Home", "2-Car Garage"],
            image_urls=["/assets/demo/grove-villa-1.jpg"],
            status="available",
            is_featured=True,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111106"),
            title="Key Biscayne Waterfront Estate Villa (Demo)",
            description=(
                "Fictional demo listing: Private gated waterfront estate with 75-foot yacht dock, "
                "infinity-edge pool, and panoramic bay sunset views."
            ),
            price=4950000.00,
            property_type="villa",
            listing_type="sale",
            bedrooms=5,
            bathrooms=5.5,
            area_sqft=4950,
            city="Key Biscayne",
            locality="Key Biscayne",
            address="520 Demo Harbor Ln, Key Biscayne, FL 33149",
            amenities=["Waterfront", "Dock", "Ocean View", "Pool", "Wine Cellar"],
            image_urls=["/assets/demo/key-biscayne-villa-1.jpg"],
            status="available",
            is_featured=True,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111107"),
            title="Coral Gables Mediterranean Townhouse (Demo)",
            description=(
                "Fictional demo listing: Refined 3-bedroom townhouse near Miracle Mile with "
                "private courtyard patio, chef's kitchen, and custom millwork."
            ),
            price=1290000.00,
            property_type="townhouse",
            listing_type="sale",
            bedrooms=3,
            bathrooms=3.5,
            area_sqft=2340,
            city="Coral Gables",
            locality="Coral Gables",
            address="815 Demo Sevilla Ave, Coral Gables, FL 33134",
            amenities=["Courtyard", "Parking", "Chef Kitchen", "Pet Friendly"],
            image_urls=["/assets/demo/coral-gables-th-1.jpg"],
            status="available",
            is_featured=False,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111108"),
            title="Design District Atelier Residence (Demo)",
            description=(
                "Fictional demo listing: Sleek turnkey rental suite in Miami Design District "
                "with private sky terrace, wellness spa, and walkable luxury boutiques."
            ),
            price=6400.00,
            property_type="apartment",
            listing_type="rent",
            bedrooms=2,
            bathrooms=2.0,
            area_sqft=1410,
            city="Miami",
            locality="Design District",
            address="3900 Demo NE 2nd Ave, Unit 908, Miami, FL 33137",
            amenities=["Terrace", "Concierge", "Fitness Center", "Pool"],
            image_urls=["/assets/demo/design-district-apt-1.jpg"],
            status="available",
            is_featured=False,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111109"),
            title="Brickell Key Harbor Rental Condo (Demo)",
            description=(
                "Fictional demo listing: Furnished 1-bedroom waterfront rental on Brickell Key "
                "with bayfront promenade access and 24-hour concierge."
            ),
            price=4650.00,
            property_type="condo",
            listing_type="rent",
            bedrooms=1,
            bathrooms=1.5,
            area_sqft=960,
            city="Miami",
            locality="Brickell",
            address="700 Demo Brickell Key Blvd, Unit 1104, Miami, FL 33131",
            amenities=["Bay View", "Concierge", "Pool", "Parking"],
            image_urls=["/assets/demo/brickell-key-rent-1.jpg"],
            status="available",
            is_featured=False,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
        Property(
            id=uuid.UUID("11111111-1111-4111-8111-111111111110"),
            title="Coconut Grove Gables Reserve Residence (Demo)",
            description=(
                "Fictional demo listing: Single-family luxury residence currently under offer, "
                "featuring resort courtyard and smart security."
            ),
            price=2150000.00,
            property_type="single_family",
            listing_type="sale",
            bedrooms=4,
            bathrooms=3.5,
            area_sqft=2980,
            city="Miami",
            locality="Coconut Grove",
            address="2940 Demo Matilda St, Miami, FL 33133",
            amenities=["Pool", "Garden", "Parking"],
            image_urls=["/assets/demo/grove-sf-1.jpg"],
            status="under_offer",
            is_featured=False,
            is_demo=True,
            demo_disclaimer=DEMO_DISCLAIMER,
        ),
    ]
    db.add_all(properties)
    db.flush()

    # Demo Leads
    lead_1 = Lead(
        id=uuid.UUID("22222222-2222-4222-8222-222222222201"),
        name="Elena Vance (Demo)",
        email="elena.vance@example.com",
        phone="+1-305-555-0142",
        intent="buy",
        budget_min=750000.0,
        budget_max=900000.0,
        preferred_location="Brickell",
        property_type="condo",
        bedrooms=2,
        timeline="immediate",
        requirements=["bay view", "concierge", "pool"],
        notes="Relocating to Miami next month for finance role.",
        follow_up_consent=True,
        status="viewing_scheduled",
        source="ai_chat",
        is_demo=True,
    )
    apply_lead_score(lead_1, user_message_count=2, has_appointment=True)

    # Hot lead WITHOUT contact details (verifies rule: missing contact alone != Cold)
    lead_2 = Lead(
        id=uuid.UUID("22222222-2222-4222-8222-222222222202"),
        name=None,
        email=None,
        phone=None,
        intent="buy",
        budget_min=2000000.0,
        budget_max=3000000.0,
        preferred_location="Coconut Grove",
        property_type="villa",
        bedrooms=4,
        timeline="1_3_months",
        requirements=["pool", "garden"],
        notes="Pre-approved buyer browsing privately before sharing contact info.",
        follow_up_consent=False,
        status="qualified",
        source="ai_chat",
        is_demo=True,
    )
    apply_lead_score(lead_2, user_message_count=1, has_appointment=False)

    # Warm lead WITH email provided, WITHOUT follow-up consent (verifies consent rule)
    lead_3 = Lead(
        id=uuid.UUID("22222222-2222-4222-8222-222222222203"),
        name="Marcus Sterling (Demo)",
        email="marcus.sterling@example.com",
        phone=None,
        intent="buy",
        budget_min=None,
        budget_max=1400000.0,
        preferred_location="Coral Gables",
        property_type="townhouse",
        bedrooms=3,
        timeline="3_6_months",
        requirements=["parking"],
        notes="Provided email for PDF brochure only; has not consented to follow-up.",
        follow_up_consent=False,
        status="new",
        source="website_form",
        is_demo=True,
    )
    apply_lead_score(lead_3, user_message_count=0, has_appointment=False)

    lead_4 = Lead(
        id=uuid.UUID("22222222-2222-4222-8222-222222222204"),
        name="Sophia Chen (Demo)",
        email="sophia.chen@example.com",
        phone="+1-305-555-0188",
        intent="rent",
        budget_min=4500.0,
        budget_max=7000.0,
        preferred_location="Design District",
        property_type="apartment",
        bedrooms=2,
        timeline="immediate",
        requirements=["terrace", "fitness center"],
        notes="Looking for 12-month executive lease.",
        follow_up_consent=True,
        status="viewing_scheduled",
        source="ai_chat",
        is_demo=True,
    )
    apply_lead_score(lead_4, user_message_count=1, has_appointment=True)

    lead_5 = Lead(
        id=uuid.UUID("22222222-2222-4222-8222-222222222205"),
        name=None,
        email=None,
        phone=None,
        intent="unknown",
        budget_min=None,
        budget_max=None,
        preferred_location="Miami Beach",
        property_type=None,
        bedrooms=None,
        timeline="exploring",
        requirements=[],
        notes="Early-stage browser exploring Miami neighborhoods.",
        follow_up_consent=False,
        status="new",
        source="ai_chat",
        is_demo=True,
    )
    apply_lead_score(lead_5, user_message_count=0, has_appointment=False)

    lead_6 = Lead(
        id=uuid.UUID("22222222-2222-4222-8222-222222222206"),
        name="Devon Brooks (Demo)",
        email="devon.brooks@example.com",
        phone="+1-305-555-0115",
        intent="buy",
        budget_min=3000000.0,
        budget_max=5000000.0,
        preferred_location="Key Biscayne",
        property_type="villa",
        bedrooms=5,
        timeline="1_3_months",
        requirements=["waterfront", "dock"],
        notes="Interested in yacht dock estates.",
        follow_up_consent=True,
        status="contacted",
        source="demo_seed",
        is_demo=True,
    )
    apply_lead_score(lead_6, user_message_count=0, has_appointment=False)

    db.add_all([lead_1, lead_2, lead_3, lead_4, lead_5, lead_6])
    db.flush()

    # Demo Conversations & Messages
    conv_1 = Conversation(
        id=uuid.UUID("33333333-3333-4333-8333-333333333301"),
        lead_id=lead_1.id,
        title="2BR Condo in Brickell under $900,000",
        channel="web_chat",
        status="active",
        extracted_fields={
            "intent": "buy",
            "bedrooms": 2,
            "property_type": "condo",
            "preferred_location": "Brickell",
            "budget_max": 900000,
            "timeline": "immediate",
        },
        is_demo=True,
    )
    conv_2 = Conversation(
        id=uuid.UUID("33333333-3333-4333-8333-333333333302"),
        lead_id=lead_2.id,
        title="4BR Villa in Coconut Grove under $3,000,000",
        channel="web_chat",
        status="active",
        extracted_fields={
            "intent": "buy",
            "bedrooms": 4,
            "property_type": "villa",
            "preferred_location": "Coconut Grove",
            "budget_max": 3000000,
            "timeline": "1_3_months",
        },
        is_demo=True,
    )
    conv_3 = Conversation(
        id=uuid.UUID("33333333-3333-4333-8333-333333333303"),
        lead_id=lead_4.id,
        title="2BR Apartment in Design District under $7,000",
        channel="web_chat",
        status="completed",
        extracted_fields={
            "intent": "rent",
            "bedrooms": 2,
            "property_type": "apartment",
            "preferred_location": "Design District",
            "budget_max": 7000,
            "timeline": "immediate",
        },
        is_demo=True,
    )
    db.add_all([conv_1, conv_2, conv_3])
    db.flush()

    now = utcnow()
    messages = [
        Message(
            conversation_id=conv_1.id,
            role="user",
            content="I'm looking for a 2-bedroom condo in Brickell under $900,000.",
            recommended_property_ids=[],
            created_at=now - timedelta(hours=3, minutes=20),
        ),
        Message(
            conversation_id=conv_1.id,
            role="assistant",
            content=(
                "I found Brickell Bayfront Glass Residence (Demo) at $845,000 with 2 bedrooms "
                "and bay views. When are you planning to move?"
            ),
            recommended_property_ids=["11111111-1111-4111-8111-111111111101"],
            created_at=now - timedelta(hours=3, minutes=19),
        ),
        Message(
            conversation_id=conv_1.id,
            role="user",
            content="Next month. Yes, you can contact me at elena.vance@example.com to schedule a tour.",
            recommended_property_ids=[],
            created_at=now - timedelta(hours=3, minutes=15),
        ),
        Message(
            conversation_id=conv_2.id,
            role="user",
            content="Show me 4-bedroom villas in Coconut Grove up to $3M with a pool.",
            recommended_property_ids=[],
            created_at=now - timedelta(hours=2, minutes=10),
        ),
        Message(
            conversation_id=conv_2.id,
            role="assistant",
            content="Coconut Grove Canopy Modern Villa (Demo) is available at $2,680,000.",
            recommended_property_ids=["11111111-1111-4111-8111-111111111105"],
            created_at=now - timedelta(hours=2, minutes=9),
        ),
        Message(
            conversation_id=conv_3.id,
            role="user",
            content="Need a 2-bedroom luxury rental in Design District under $7,000/mo ASAP.",
            recommended_property_ids=[],
            created_at=now - timedelta(hours=1, minutes=30),
        ),
        Message(
            conversation_id=conv_3.id,
            role="assistant",
            content="Design District Atelier Residence (Demo) is available for $6,400/mo.",
            recommended_property_ids=["11111111-1111-4111-8111-111111111108"],
            created_at=now - timedelta(hours=1, minutes=29),
        ),
    ]
    db.add_all(messages)
    db.flush()

    # Demo future appointments using agency timezone slots
    settings = get_settings()
    tz = ZoneInfo(settings.APPOINTMENT_TIMEZONE)
    tomorrow = now.astimezone(tz).date() + timedelta(days=1)
    day_after = tomorrow + timedelta(days=1)

    slot1_start = datetime.combine(tomorrow, time(10, 0), tzinfo=tz).astimezone(timezone.utc)
    slot2_start = datetime.combine(tomorrow, time(14, 0), tzinfo=tz).astimezone(timezone.utc)
    slot3_start = datetime.combine(day_after, time(11, 0), tzinfo=tz).astimezone(timezone.utc)

    appts = [
        Appointment(
            id=uuid.UUID("44444444-4444-4444-8444-444444444401"),
            lead_id=lead_1.id,
            conversation_id=conv_1.id,
            property_id=properties[0].id,
            scheduled_start=slot1_start,
            scheduled_end=slot1_start + timedelta(hours=1),
            visitor_name="Elena Vance (Demo)",
            visitor_email="elena.vance@example.com",
            visitor_phone="+1-305-555-0142",
            notes="Demo viewing for Brickell Bayfront Glass Residence.",
            status="confirmed",
            is_demo=True,
        ),
        Appointment(
            id=uuid.UUID("44444444-4444-4444-8444-444444444402"),
            lead_id=lead_4.id,
            conversation_id=conv_3.id,
            property_id=properties[7].id,
            scheduled_start=slot2_start,
            scheduled_end=slot2_start + timedelta(hours=1),
            visitor_name="Sophia Chen (Demo)",
            visitor_email="sophia.chen@example.com",
            visitor_phone="+1-305-555-0188",
            notes="Demo lease tour in Design District.",
            status="confirmed",
            is_demo=True,
        ),
        Appointment(
            id=uuid.UUID("44444444-4444-4444-8444-444444444403"),
            lead_id=lead_6.id,
            conversation_id=None,
            property_id=properties[5].id,
            scheduled_start=slot3_start,
            scheduled_end=slot3_start + timedelta(hours=1),
            visitor_name="Devon Brooks (Demo)",
            visitor_email="devon.brooks@example.com",
            visitor_phone="+1-305-555-0115",
            notes="Private boat-dock inspection (demo).",
            status="confirmed",
            is_demo=True,
        ),
    ]
    db.add_all(appts)
    db.commit()

    return {
        "properties": len(properties),
        "leads": 6,
        "conversations": 3,
        "appointments": 3,
    }


def main() -> None:
    """CLI entrypoint for seeding demo data."""
    reset = "--reset" in sys.argv
    with SessionLocal() as db:
        counts = seed_demo_data(db, reset=reset)
        print(f"Seeded Skyline Realty demo database: {counts}")


if __name__ == "__main__":
    main()
