"""Public entrypoint for Agent 1's FastAPI app."""
from __future__ import annotations

import logging

from .config import Settings
from .errors import ConversationNotFoundError
from .gateway import BackendGateway
from .graph.builder import build_graph
from .graph.nodes import AssistantNodes
from .providers.router import LLMClient, LLMRouter
from .schemas import ChatTurnInput, ChatTurnOutput
from .templates import SAFE_FALLBACK

log = logging.getLogger("estatepilot_ai.service")


class AssistantService:
    """Build ONCE at app startup (compiles the graph) and reuse for every request."""

    def __init__(self, gateway: BackendGateway, llm: LLMClient | None = None, settings: Settings | None = None):
        self.settings = settings or Settings.from_env()
        if llm is None:
            router = LLMRouter.from_settings(self.settings)
            llm = router if router.providers else None  # no keys -> deterministic offline mode
        self.llm = llm
        self._graph = build_graph(AssistantNodes(gateway, llm, self.settings))

    async def handle_message(self, request: ChatTurnInput) -> ChatTurnOutput:
        message = (request.message or "").strip()
        if not message:
            raise ValueError("message must not be empty")
        request = request.model_copy(update={"message": message[: self.settings.max_user_message_chars]})
        try:
            state = await self._graph.ainvoke({"request": request})
        except ConversationNotFoundError:
            raise
        except Exception as exc:  # never leak internals to visitors
            log.exception("assistant turn failed: %s", type(exc).__name__)
            return ChatTurnOutput(conversation_id=request.conversation_id, assistant_message=SAFE_FALLBACK,
                                  degraded=True, error_code="assistant_internal_error")
        booking = state.get("booking")
        confirmed = booking is not None and booking.status == "confirmed"
        memory_payload = state["memory"].model_dump(mode="json")
        # Contact details stay in Agent 1's lead record; only non-PII state is
        # returned for conversation-memory persistence.
        memory_payload["contact"]["name"] = None
        memory_payload["contact"]["email"] = None
        memory_payload["contact"]["phone"] = None
        return ChatTurnOutput(
            conversation_id=state.get("conversation_id"),
            assistant_message=state["assistant_message"],
            recommendations=state.get("recommendations") or [],
            lead=state.get("lead"),
            appointment=booking.appointment if confirmed else None,
            available_slots=state.get("slots") or [],
            assistant_memory=memory_payload,
            degraded=bool(state.get("degraded")),
            error_code=None if state.get("persisted", False) else "conversation_not_persisted",
        )


async def handle_chat_message(request: ChatTurnInput, *, gateway: BackendGateway,
                              llm: LLMClient | None = None, settings: Settings | None = None) -> ChatTurnOutput:
    """Convenience wrapper. Prefer a long-lived AssistantService in production."""
    return await AssistantService(gateway, llm, settings).handle_message(request)
