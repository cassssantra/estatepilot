"""LLMRouter: primary provider, fallback provider, retries, JSON repair."""
from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from typing import Awaitable, Callable, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from ..config import Settings
from .base import RETRYABLE, AllProvidersFailedError, LLMMessage, LLMProvider, ProviderError, ProviderErrorKind
from .gemini_provider import GeminiProvider
from .groq_provider import GroqProvider

log = logging.getLogger("estatepilot_ai.llm")
T = TypeVar("T", bound=BaseModel)


@dataclass
class LLMResult:
    text: str
    provider: str


class LLMClient(Protocol):
    """What the graph needs from an LLM layer (LLMRouter, or a test fake)."""

    async def generate_text(self, messages: list[LLMMessage], *, temperature: float = 0.4, max_tokens: int = 500) -> LLMResult: ...

    async def generate_model(self, messages: list[LLMMessage], model_cls: type[T], *, max_tokens: int = 500) -> tuple[T, str]: ...


def extract_json_object(text: str) -> dict:
    """Parse a JSON object from model output, tolerating code fences and chatter."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        value = json.loads(cleaned[start : end + 1])
    if not isinstance(value, dict):
        raise ValueError("JSON root is not an object")
    return value


class LLMRouter:
    def __init__(
        self,
        providers: list[LLMProvider],
        *,
        max_retries: int = 1,
        backoff_seconds: float = 0.5,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ):
        self.providers = providers
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self._sleep = sleep

    @classmethod
    def from_settings(cls, settings: Settings) -> "LLMRouter":
        built: dict[str, LLMProvider] = {}
        if settings.groq_api_key and settings.groq_model:
            built["groq"] = GroqProvider(settings.groq_api_key, settings.groq_model, settings.llm_timeout_seconds)
        if settings.gemini_api_key and settings.gemini_model:
            built["gemini"] = GeminiProvider(settings.gemini_api_key, settings.gemini_model, settings.llm_timeout_seconds)
        ordered = [built[n] for n in (settings.llm_primary, settings.llm_fallback) if n in built]
        ordered += [p for n, p in built.items() if p not in ordered]
        return cls(ordered, max_retries=settings.llm_max_retries)

    # ------------------------------------------------------------------ #
    async def _call(self, provider: LLMProvider, messages, **kw) -> str:
        attempt = 0
        while True:
            try:
                return await provider.generate(messages, **kw)
            except ProviderError as exc:
                if exc.kind in RETRYABLE and attempt < self.max_retries:
                    attempt += 1
                    await self._sleep(self.backoff_seconds * attempt)
                    continue
                raise
            except Exception:  # unexpected provider bug: sanitise
                raise ProviderError(getattr(provider, "name", "unknown"), ProviderErrorKind.NETWORK) from None

    async def generate_text(self, messages: list[LLMMessage], *, temperature: float = 0.4, max_tokens: int = 500) -> LLMResult:
        attempts: list[tuple[str, str]] = []
        for provider in self.providers:
            try:
                text = await self._call(provider, messages, json_mode=False, temperature=temperature, max_tokens=max_tokens)
                return LLMResult(text=text, provider=provider.name)
            except ProviderError as exc:
                attempts.append((exc.provider, exc.kind.value))
                log.warning("LLM provider failed: %s", exc)
        raise AllProvidersFailedError(attempts)

    async def generate_model(self, messages: list[LLMMessage], model_cls: type[T], *, max_tokens: int = 500) -> tuple[T, str]:
        attempts: list[tuple[str, str]] = []
        for provider in self.providers:
            convo = list(messages)
            for repair in (False, True):
                try:
                    text = await self._call(provider, convo, json_mode=True, temperature=0.0, max_tokens=max_tokens)
                except ProviderError as exc:
                    attempts.append((exc.provider, exc.kind.value))
                    log.warning("LLM provider failed: %s", exc)
                    break  # go to next provider
                try:
                    return model_cls.model_validate(extract_json_object(text)), provider.name
                except (ValueError, ValidationError):
                    if repair:
                        attempts.append((provider.name, ProviderErrorKind.MALFORMED.value))
                        log.warning("LLM provider returned malformed output: %s", provider.name)
                        break
                    convo = [
                        *messages,
                        LLMMessage("assistant", text[:1500]),
                        LLMMessage("user", "That was not valid JSON for the required schema. Reply again with ONLY the JSON object."),
                    ]
        raise AllProvidersFailedError(attempts)
