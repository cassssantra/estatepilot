"""Gemini (generateContent REST API) over httpx."""
from __future__ import annotations

import httpx

from .base import LLMMessage, ProviderError, ProviderErrorKind
from .groq_provider import classify_status


class GeminiProvider:
    name = "gemini"
    BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, api_key: str, model: str, timeout: float = 20.0, transport: httpx.AsyncBaseTransport | None = None):
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._transport = transport

    def __repr__(self) -> str:
        return f"GeminiProvider(model={self._model!r})"

    async def generate(self, messages: list[LLMMessage], *, json_mode: bool = False, temperature: float = 0.2, max_tokens: int = 700) -> str:
        system = "\n\n".join(m.content for m in messages if m.role == "system")
        contents = [
            {"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]}
            for m in messages
            if m.role != "system"
        ]
        gen_cfg: dict = {"temperature": temperature, "maxOutputTokens": max_tokens}
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"
        payload: dict = {"contents": contents, "generationConfig": gen_cfg}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        url = f"{self.BASE}/{self._model}:generateContent"
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                resp = await client.post(url, json=payload, headers={"x-goog-api-key": self._api_key})
        except httpx.TimeoutException:
            raise ProviderError(self.name, ProviderErrorKind.TIMEOUT) from None
        except httpx.HTTPError:
            raise ProviderError(self.name, ProviderErrorKind.NETWORK) from None
        err = classify_status(self.name, resp.status_code)
        if err:
            raise err
        try:
            data = resp.json()
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts)
        except Exception:
            raise ProviderError(self.name, ProviderErrorKind.MALFORMED) from None
        if not text.strip():
            raise ProviderError(self.name, ProviderErrorKind.MALFORMED)
        return text
