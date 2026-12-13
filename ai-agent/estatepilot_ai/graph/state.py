"""Typed graph state. User-visible output and internal traces are kept apart."""
import operator
from typing import Annotated, Any, TypedDict

from ..schemas import (
    AssistantMemory, BookingResult, ChatMessage, ChatTurnInput, Intent, LeadSnapshot,
    MessageAnalysis, Preferences, PropertySummary, ResponseFacts, Slot,
)


class AssistantState(TypedDict, total=False):
    # input
    request: ChatTurnInput
    # loaded
    conversation_id: str | None
    lead_id: str | None
    history: list[ChatMessage]
    memory: AssistantMemory
    prior_preferences: Preferences
    first_turn: bool
    # analysis
    analysis: MessageAnalysis
    llm_available: bool
    turn_intent: Intent
    selected_slot: Slot | None
    consent_change: str | None
    contact_received: bool
    # tool results
    lead: LeadSnapshot | None
    recommendations: list[PropertySummary]
    search_performed: bool
    search_error: bool
    slots: list[Slot]
    booking: BookingResult | None
    appointment_note: str | None
    focus_property_title: str | None
    # response
    facts: ResponseFacts
    assistant_message: str
    persisted: bool
    # accumulators
    degraded: Annotated[bool, operator.or_]
    tool_trace: Annotated[list[dict[str, Any]], operator.add]  # INTERNAL ONLY; never returned to visitors
