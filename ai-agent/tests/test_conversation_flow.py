from estatepilot_ai.schemas import ChatTurnInput
from estatepilot_ai.templates import QUESTION_TEXT
from conftest import make_service, say


async def test_missing_info_triggers_concise_followups_and_no_search(gw):
    out = await say(make_service(gw), "I want to buy something")
    assert gw.search_calls == []  # no criteria -> no search
    assert out.recommendations == []
    asked = [t for t in QUESTION_TEXT.values() if t in out.assistant_message]
    assert 1 <= len(asked) <= 2


async def test_recommendations_come_only_from_backend(gw):
    out = await say(make_service(gw), "I'm looking for a 2-bedroom condo in Miami under $900,000")
    ids = {p.id for p in out.recommendations}
    assert ids == {"prop-1", "prop-2"}
    for p in out.recommendations:
        assert p.title in out.assistant_message
    assert "demo" in out.assistant_message.lower()


async def test_unavailable_status_is_filtered(gw):
    out = await say(make_service(gw), "I'm looking for a loft in Miami")
    assert all(p.id != "prop-4" for p in out.recommendations)


async def test_no_match_says_so_and_asks_what_to_change(gw):
    out = await say(make_service(gw), "I'm looking for a 6-bedroom mansion in Miami under $100,000")
    assert out.recommendations == []
    assert "couldn't find a matching demo listing" in out.assistant_message
    assert "adjust" in out.assistant_message


async def test_state_survives_between_turns(gw):
    svc = make_service(gw)
    first = await say(svc, "I'm looking to buy a condo")
    second = await say(svc, "In Miami please, budget up to $900k", cid=first.conversation_id)
    assert gw.search_calls[-1].property_type == "condo"
    assert gw.search_calls[-1].location == "Miami"
    assert second.conversation_id == first.conversation_id


async def test_raising_budget_triggers_new_search_and_finds_match(gw):
    svc = make_service(gw)
    a = await say(svc, "I'm looking for a villa in Miami under $100,000")
    assert a.recommendations == []
    b = await say(svc, "Let's raise the budget to $3 million", cid=a.conversation_id)
    assert [p.id for p in b.recommendations] == ["prop-3"]


async def test_no_match_asks_only_the_adjust_question(gw):
    out = await say(make_service(gw), "I'm looking for a 6-bedroom mansion in Miami under $100,000")
    assert "timeline" not in out.assistant_message.lower()
