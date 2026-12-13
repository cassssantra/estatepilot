from conftest import make_service, say


async def test_email_alone_is_never_consent(gw):
    svc = make_service(gw)
    out = await say(svc, "I want to buy a condo in Miami, my email is jane@example.com")
    assert gw.score_calls[-1].email == "jane@example.com"
    assert gw.score_calls[-1].follow_up_consent is False
    assert "OK for our team to follow up" in out.assistant_message  # asked separately
    assert "optional" in out.assistant_message.lower() or "your choice" in out.assistant_message.lower()


async def test_explicit_yes_after_ask_grants_consent(gw):
    svc = make_service(gw)
    a = await say(svc, "I want to buy a condo in Miami, my email is jane@example.com")
    await say(svc, "yes that's fine", cid=a.conversation_id)
    assert gw.score_calls[-1].follow_up_consent is True


async def test_yes_without_being_asked_is_not_consent(gw):
    svc = make_service(gw)
    a = await say(svc, "I want to buy a condo in Miami")
    await say(svc, "yes", cid=a.conversation_id)
    assert gw.score_calls[-1].follow_up_consent is False


async def test_decline_is_respected_and_never_reasked(gw):
    svc = make_service(gw)
    a = await say(svc, "I want to buy a condo in Miami, jane@example.com")
    b = await say(svc, "please don't contact me", cid=a.conversation_id)
    assert gw.score_calls[-1].follow_up_consent is False
    assert "won't ask" in b.assistant_message
    c = await say(svc, "show me more options", cid=a.conversation_id)
    assert "follow up" not in c.assistant_message


async def test_scoring_is_delegated_to_backend(gw):
    out = await say(make_service(gw), "I want to buy a condo in Miami within 3 months")
    assert out.lead.score == 77 and out.lead.category == "Hot"  # exactly what backend returned
    call = gw.score_calls[-1]
    assert call.timeline == "within 3 months" and call.user_message_count == 1


async def test_bare_greeting_creates_no_lead(gw):
    out = await say(make_service(gw), "hello")
    assert out.lead is None and gw.score_calls == []
