import pytest

from estatepilot_ai import AssistantService, ChatTurnInput, Settings
from estatepilot_ai.testing import FakeGateway, FakeLLM


@pytest.fixture
def gw():
    return FakeGateway()


@pytest.fixture
def settings():
    return Settings()


def make_service(gw, llm=None, settings=None):
    return AssistantService(gw, llm=llm, settings=settings or Settings())


async def say(svc, text, cid=None, **kw):
    return await svc.handle_message(ChatTurnInput(conversation_id=cid, message=text, **kw))
