"""Groq (OpenAI-compatible chat completions) over httpx."""
from __future__ import annotations

import httpx

from .base import LLMMessage, ProviderError, ProviderErrorKind

import logging

log = logging.getLogger("estatepilot_ai.llm")

def classify_status(provider: str, status: int) -> ProviderError | None:
    if status < 400:
        return None
    if status == 429:
        return ProviderError(provider, ProviderErrorKind.RATE_LIMIT, status)
    if status in (401, 403):
        return ProviderError(provider, ProviderErrorKind.AUTH, status)
    if status >= 500:
        return ProviderError(provider, ProviderErrorKind.SERVER, status)
    return ProviderError(provider, ProviderErrorKind.BAD_REQUEST, status)


class GroqProvider:
    name = "groq"
    URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str, model: str, timeout: float = 20.0, transport: httpx.AsyncBaseTransport | None = None):
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._transport = transport

    def __repr__(self) -> str:  # never print the key
        return f"GroqProvider(model={self._model!r})"

    async def generate(self, messages: list[LLMMessage], *, json_mode: bool = False, temperature: float = 0.2, max_tokens: int = 700) -> str:
        payload: dict = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                resp = await client.post(self.URL, json=payload, headers={"Authorization": f"Bearer {self._api_key}"})
        except httpx.TimeoutException:
            raise ProviderError(self.name, ProviderErrorKind.TIMEOUT) from None
        except httpx.HTTPError:
            raise ProviderError(self.name, ProviderErrorKind.NETWORK) from None
        if resp.status_code >= 400:
            log.warning(
                "Groq API error %s: %s",
                resp.status_code,
                resp.text[:1000],
            )

        err = classify_status(self.name, resp.status_code)
        if err:
            raise err
        try:
            text = resp.json()["choices"][0]["message"]["content"]
        except Exception:
            raise ProviderError(self.name, ProviderErrorKind.MALFORMED) from None
        if not isinstance(text, str) or not text.strip():
            raise ProviderError(self.name, ProviderErrorKind.MALFORMED)
        return text
