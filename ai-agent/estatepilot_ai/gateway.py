"""BackendGateway: the ONLY way the assistant touches inventory, scoring, slots, bookings and storage.

Agent 1's FastAPI app provides an implementation (direct service calls or HTTP).
See adapters/agent1_adapter.py for the template to finish after the contract handoff.

Rules every implementation must honour:
* search_properties / get_property_details read the real database.
* refresh_lead_score runs the deterministic backend scoring service (max 100) and
  upserts the lead; the assistant never computes or adjusts scores.
* book_appointment revalidates the slot and persists transactionally; it returns
  status="conflict" when the slot was taken, "confirmed" only after commit.
* Raise ConversationNotFoundError from load_conversation for unknown ids and
  BackendUnavailableError (or any Exception) for infrastructure failures.
"""
from __future__ import annotations

from typing import Protocol

from .schemas import (
    BookingRequest, BookingResult, ConversationSnapshot, LeadScoreInput, LeadSnapshot,
    PersistRequest, PersistResult, PropertyDetail, SearchCriteria, SearchResult, Slot, SlotQuery,
)


class BackendGateway(Protocol):
    async def load_conversation(self, conversation_id: str) -> ConversationSnapshot: ...

    async def search_properties(self, criteria: SearchCriteria) -> SearchResult: ...

    async def get_property_details(self, property_id: str) -> PropertyDetail | None: ...

    async def refresh_lead_score(self, data: LeadScoreInput) -> LeadSnapshot | None: ...

    async def get_available_slots(self, query: SlotQuery) -> list[Slot]: ...

    async def book_appointment(self, request: BookingRequest) -> BookingResult: ...

    async def persist_conversation(self, request: PersistRequest) -> PersistResult: ...
