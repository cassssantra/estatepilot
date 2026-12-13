from estatepilot_ai.extraction import detect_intent, heuristic_analyze, reconcile
from estatepilot_ai.schemas import Intent, MessageAnalysis, Preferences, normalize_timeline
from estatepilot_ai.testing import FakeGateway, FakeLLM
from conftest import make_service, say


def test_contract_example_message_is_extracted():
    a = heuristic_analyze("I'm looking for a 2-bedroom condo in Miami under $900,000")
    assert a.intent == Intent.BUY
    p = a.preferences
    assert (p.bedrooms, p.property_type, p.location, p.budget_max) == (2, "condo", "Miami", 900000)


def test_intent_detection_variants():
    assert detect_intent("I want to rent a flat") == Intent.RENT
    assert detect_intent("I'd like to sell my house") == Intent.SELL
    assert detect_intent("Can I book a viewing?") == Intent.APPOINTMENT
    assert detect_intent("hello") == Intent.UNKNOWN
    assert detect_intent("hello", "buy") == Intent.GENERAL


def test_reconcile_prefers_regex_numbers_over_llm_slip():
    llm = MessageAnalysis(intent=Intent.BUY, preferences=Preferences(budget_max=900, bedrooms=2))
    heur = heuristic_analyze("2 bedroom condo under $900,000")
    assert reconcile(llm, heur).preferences.budget_max == 900000


def test_budget_range_and_timeline():
    p = heuristic_analyze("between 500 and 800k in Brickell, within 3 months").preferences
    assert (p.budget_min, p.budget_max, p.location, p.timeline) == (500000, 800000, "Brickell", "within 3 months")


async def test_llm_analysis_routes_to_search(gw):
    llm = FakeLLM(analysis=MessageAnalysis(intent=Intent.BUY, preferences=Preferences(lead_intent="buy", location="Miami", bedrooms=2)))
    out = await say(make_service(gw, llm), "show me something nice")
    assert gw.search_calls and gw.search_calls[0].location == "Miami"
    assert out.recommendations


def test_natural_relative_timeline_phrases_are_normalized():
    assert normalize_timeline("in 3 months") == "1_3_months"
    assert normalize_timeline("after 90 days") == "1_3_months"
    assert normalize_timeline("within 4 months") == "3_6_months"
    assert normalize_timeline("in 2 weeks") == "immediate"


def test_heuristic_extracts_in_three_months():
    a = heuristic_analyze("I am planning to move in 3 months")
    assert a.preferences.timeline == "in 3 months"
