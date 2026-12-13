import httpx
import pytest

from estatepilot_ai.providers import AllProvidersFailedError, LLMMessage, LLMRouter, ProviderError, ProviderErrorKind
from estatepilot_ai.providers.gemini_provider import GeminiProvider
from estatepilot_ai.providers.groq_provider import GroqProvider
from estatepilot_ai.schemas import MessageAnalysis
from estatepilot_ai.testing import FakeLLM
from conftest import make_service, say

MSGS = [LLMMessage("system", "s"), LLMMessage("user", "u")]


def groq(handler):
    return GroqProvider("SECRET-KEY-123", "m", transport=httpx.MockTransport(handler))


def gemini(handler):
    return GeminiProvider("SECRET-KEY-456", "m", transport=httpx.MockTransport(handler))


async def _nosleep(_):
    return None


OK_GROQ = lambda req: httpx.Response(200, json={"choices": [{"message": {"content": '{"intent":"buy"}'}}]})
OK_GEMINI = lambda req: httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": '{"intent":"rent"}'}]}}]})


async def test_groq_rate_limit_falls_back_to_gemini():
    r = LLMRouter([groq(lambda q: httpx.Response(429)), gemini(OK_GEMINI)], sleep=_nosleep)
    model, provider = await r.generate_model(MSGS, MessageAnalysis)
    assert provider == "gemini" and model.intent.value == "rent"


async def test_malformed_json_gets_one_repair_then_falls_back():
    calls = {"n": 0}

    def bad(req):
        calls["n"] += 1
        return httpx.Response(200, json={"choices": [{"message": {"content": "sure! here you go"}}]})

    r = LLMRouter([groq(bad), gemini(OK_GEMINI)], sleep=_nosleep)
    _, provider = await r.generate_model(MSGS, MessageAnalysis)
    assert calls["n"] == 2 and provider == "gemini"


async def test_timeout_is_retried_then_fallback():
    n = {"c": 0}

    def boom(req):
        n["c"] += 1
        raise httpx.ReadTimeout("slow")

    r = LLMRouter([groq(boom), gemini(OK_GEMINI)], max_retries=1, sleep=_nosleep)
    _, provider = await r.generate_model(MSGS, MessageAnalysis)
    assert n["c"] == 2 and provider == "gemini"


async def test_all_fail_raises_sanitised_error_without_secrets():
    r = LLMRouter([groq(lambda q: httpx.Response(500, text="SECRET-KEY-123 leaked")), gemini(lambda q: httpx.Response(401))],
                  max_retries=0, sleep=_nosleep)
    with pytest.raises(AllProvidersFailedError) as ei:
        await r.generate_text(MSGS)
    assert "SECRET" not in str(ei.value) and "SECRET" not in repr(r.providers)


async def test_fenced_json_is_accepted():
    fenced = lambda q: httpx.Response(200, json={"choices": [{"message": {"content": '```json\n{"intent":"sell"}\n```'}}]})
    model, _ = await LLMRouter([groq(fenced)]).generate_model(MSGS, MessageAnalysis)
    assert model.intent.value == "sell"


def test_router_from_settings_requires_key_and_model():
    from estatepilot_ai import Settings
    assert LLMRouter.from_settings(Settings(groq_api_key="k")).providers == []
    r = LLMRouter.from_settings(Settings(groq_api_key="k", groq_model="m", gemini_api_key="g", gemini_model="n"))
    assert [p.name for p in r.providers] == ["groq", "gemini"]


# ---- assistant-level behaviour ---------------------------------------------
async def test_total_provider_failure_returns_safe_reply_and_preserves_state(gw):
    svc = make_service(gw, FakeLLM(fail=True))
    out = await say(svc, "I'm looking for a 2-bedroom condo in Miami under $900,000")
    assert out.degraded is True
    assert out.conversation_id and gw.persist_calls  # state saved
    assert "timeout" not in out.assistant_message and "rate_limit" not in out.assistant_message
    assert gw.persist_calls[-1].memory["preferences"]["budget_max"] == 900000
    assert {p.id for p in out.recommendations} == {"prop-1", "prop-2"}  # still tool-backed


async def test_llm_invented_price_is_rejected(gw):
    llm = FakeLLM(analysis=None, compose="I found a stunning condo for $450,000 right on the beach!")
    out = await say(make_service(gw, llm), "I'm looking for a 2-bedroom condo in Miami under $900,000")
    assert "450,000" not in out.assistant_message
    assert "Demo Bayview Condo" in out.assistant_message  # template fallback used


async def test_good_llm_reply_is_used(gw):
    llm = FakeLLM(analysis=None, compose="Here are two demo condos under $900,000 in Miami. What's your timeline for moving?")
    out = await say(make_service(gw, llm), "I'm looking for a 2-bedroom condo in Miami under $900,000")
    assert out.assistant_message.startswith("Here are two demo condos")


async def test_backend_persist_failure_does_not_crash(gw):
    gw.fail_persist = True
    out = await say(make_service(gw), "I want to buy a condo in Miami")
    assert out.degraded and out.error_code == "conversation_not_persisted" and out.assistant_message


async def test_unknown_conversation_id_propagates_for_404(gw):
    from estatepilot_ai import ConversationNotFoundError
    with pytest.raises(ConversationNotFoundError):
        await say(make_service(gw), "hi", cid="nope")


async def test_empty_message_rejected(gw):
    with pytest.raises(ValueError):
        await say(make_service(gw), "   ")
