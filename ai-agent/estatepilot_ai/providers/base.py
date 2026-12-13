"""Provider abstraction: errors, message type, Protocol."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal, Protocol


class ProviderErrorKind(str, Enum):
    RATE_LIMIT = "rate_limit"
    TIMEOUT = "timeout"
    NETWORK = "network"
    SERVER = "server"
    AUTH = "auth"
    BAD_REQUEST = "bad_request"
    MALFORMED = "malformed"
    UNCONFIGURED = "unconfigured"


RETRYABLE = {ProviderErrorKind.TIMEOUT, ProviderErrorKind.NETWORK, ProviderErrorKind.SERVER}


class ProviderError(Exception):
    """Sanitised provider failure. Never carries keys, URLs, or raw response bodies."""

    def __init__(self, provider: str, kind: ProviderErrorKind, status: int | None = None):
        self.provider = provider
        self.kind = kind
        self.status = status
        super().__init__(f"{provider}:{kind.value}" + (f":{status}" if status else ""))


class AllProvidersFailedError(Exception):
    def __init__(self, attempts: list[tuple[str, str]]):
        self.attempts = attempts
        super().__init__("all LLM providers failed: " + ", ".join(f"{p}={k}" for p, k in attempts))


@dataclass
class LLMMessage:
    role: Literal["system", "user", "assistant"]
    content: str


class LLMProvider(Protocol):
    name: str

    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 700,
    ) -> str: ...
