"""Exception types raised by (or expected from) the assistant module."""
from __future__ import annotations


class AssistantError(Exception):
    """Base class for assistant errors."""


class ConversationNotFoundError(AssistantError):
    """Raised by a BackendGateway when conversation_id does not exist.

    The service re-raises this so Agent 1's FastAPI layer can return a 404.
    """


class BackendUnavailableError(AssistantError):
    """Raised by a BackendGateway when a backend call fails (DB down, 5xx, ...)."""
