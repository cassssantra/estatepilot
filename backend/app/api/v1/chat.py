"""Customer-facing AI Sales Assistant Chat endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.chat import ChatMessageRequest, ChatMessageResponse
from app.services.chat_service import handle_chat_message

router = APIRouter(prefix="/chat", tags=["Customer - Chat"])


@router.post("/message", response_model=ChatMessageResponse)
def post_chat_message(
    payload: ChatMessageRequest,
    db: Session = Depends(get_db),
) -> ChatMessageResponse:
    """Handle a customer chat message with deterministic property matching and lead scoring."""
    return handle_chat_message(db, payload)
