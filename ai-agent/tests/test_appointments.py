from estatepilot_ai.testing import FakeLLM
from conftest import make_service, say


async def _to_slots(svc):
    a = await say(svc, "I'm looking for a 2-bedroom condo under $800,000 in Miami")  # one match -> prop-1
    b = await say(svc, "Can I book a viewing?", cid=a.conversation_id)
    return a, b


async def test_offers_only_backend_slots(gw):
    _, b = await _to_slots(make_service(gw))
    assert [s.slot_id for s in b.available_slots] == ["slot-1", "slot-2", "slot-3"]
    assert b.appointment is None
    assert "confirmed" not in b.assistant_message.lower()


async def test_booking_confirmed_only_after_backend_persists(gw):
    svc = make_service(gw)
    _, b = await _to_slots(svc)
    c = await say(svc, "2", cid=b.conversation_id)
    assert gw.book_calls[-1].slot_id == "slot-2" and gw.book_calls[-1].property_id == "prop-1"
    assert c.appointment and c.appointment.id == "appt-1"
    assert "confirmed" in c.assistant_message.lower()


async def test_conflict_returns_fresh_slots_and_no_confirmation(gw):
    svc = make_service(gw)
    _, b = await _to_slots(svc)
    gw.taken.add("slot-1")  # someone else grabs it first
    c = await say(svc, "the first one", cid=b.conversation_id)
    assert c.appointment is None
    assert "just taken" in c.assistant_message
    assert "slot-1" not in [s.slot_id for s in c.available_slots]


async def test_fabricated_slot_id_is_not_booked(gw):
    svc = make_service(gw)
    _, b = await _to_slots(svc)
    c = await say(svc, "book it", cid=b.conversation_id, selected_slot_id="slot-999")
    assert gw.book_calls == [] and c.appointment is None


async def test_llm_cannot_claim_confirmation_without_booking(gw):
    llm = FakeLLM(analysis=None, compose="Great news, your viewing is confirmed for Monday at 10:00 AM!")
    svc = make_service(gw, llm)
    out = await say(svc, "Can I book a viewing?")
    assert "confirmed" not in out.assistant_message.lower()


async def test_unavailable_property_blocks_viewing(gw):
    svc = make_service(gw)
    a = await say(svc, "I'm looking for a loft in Miami")
    gw.properties[3].status = "sold"
    b = await say(svc, "book a viewing of Demo Sold Loft", cid=a.conversation_id, property_id="prop-4")
    assert b.available_slots == [] and "isn't currently available" in b.assistant_message


async def test_multiple_recommendations_ask_which_property(gw):
    svc = make_service(gw)
    a = await say(svc, "I'm looking for a 2-bedroom condo in Miami under $900,000")
    b = await say(svc, "I'd like to book a viewing", cid=a.conversation_id)
    assert b.available_slots == [] and "Which property" in b.assistant_message
