"""FastAPI HTTP entrypoint for Agent 1's `AI_AGENT_URL` delegation interface.

Run locally with:
    uvicorn estatepilot_ai.api:app --host 0.0.0.0 --port 8001

Agent 1 sets:
    AI_AGENT_URL=http://localhost:8001/api/v1/chat/message
    AI_AGENT_TIMEOUT_SECONDS=15
"""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .adapters.agent1_adapter import Agent1Gateway
from .config import Settings
from .errors import ConversationNotFoundError
from .gateway import BackendGateway
from .providers.router import LLMClient
from .schemas import ChatMessageRequest, ChatMessageResponse, ChatTurnInput
from .service import AssistantService


def _error_response(status_code: int, code: str, message: str, details=None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
    )


def create_app(
    *,
    gateway: BackendGateway | None = None,
    llm: LLMClient | None = None,
    settings: Settings | None = None,
) -> FastAPI:
    cfg = settings or Settings.from_env()
    gw = gateway or Agent1Gateway(
        base_url=cfg.backend_api_url,
        timeout=cfg.ai_agent_timeout_seconds,
        appointment_timezone=cfg.appointment_timezone,
    )
    service = AssistantService(gateway=gw, llm=llm, settings=cfg)

    application = FastAPI(title="EstatePilot AI LangGraph Service", version="1.0.0")
    application.state.assistant_service = service
    application.state.settings = cfg

    @application.exception_handler(RequestValidationError)
    async def _validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return _error_response(422, "VALIDATION_ERROR", "Invalid request payload.", exc.errors())

    @application.exception_handler(ValueError)
    async def _value_error_handler(_request: Request, exc: ValueError) -> JSONResponse:
        return _error_response(422, "VALIDATION_ERROR", str(exc))

    @application.exception_handler(ConversationNotFoundError)
    async def _not_found_handler(_request: Request, exc: ConversationNotFoundError) -> JSONResponse:
        return _error_response(404, "CONVERSATION_NOT_FOUND", f"Conversation '{exc}' was not found.")

    @application.exception_handler(Exception)
    async def _internal_error_handler(_request: Request, _exc: Exception) -> JSONResponse:
        return _error_response(500, "INTERNAL_ERROR", "An unexpected internal error occurred.")

    @application.get("/health")
    @application.get("/api/v1/health")
    async def health() -> dict:
        return {
            "status": "ok",
            "service": "EstatePilot AI LangGraph Service",
            "backend_configured": bool(getattr(gw, "base_url", None) or getattr(gw, "services", None) or gateway),
            "demo_mode": True,
        }

    async def _handle_chat(body: ChatMessageRequest) -> ChatMessageResponse:
        turn_in = ChatTurnInput(
            conversation_id=body.conversation_id,
            message=body.message,
            selected_slot_id=body.selected_slot_id,
            property_id=body.property_id,
            lead_id=body.lead_id,
            history=body.history,
            extracted_fields=body.extracted_fields,
            lead=body.lead,
        )
        out = await service.handle_message(turn_in)
        return out.to_contract_response()

    application.post("/api/v1/chat/message", response_model=ChatMessageResponse)(_handle_chat)
    application.post("/chat", response_model=ChatMessageResponse, include_in_schema=False)(_handle_chat)
    application.post("/", response_model=ChatMessageResponse, include_in_schema=False)(_handle_chat)

    return application


app = create_app()
