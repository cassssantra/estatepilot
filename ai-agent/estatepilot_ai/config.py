"""Runtime configuration. Everything comes from environment variables."""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Load the monorepo root .env for local development; environment variables still override it.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from pydantic import BaseModel, Field


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


class Settings(BaseModel):
    # --- LLM providers (model IDs and keys are NEVER hard-coded) ---
    groq_api_key: str | None = Field(default=None, repr=False)
    groq_model: str | None = None
    gemini_api_key: str | None = Field(default=None, repr=False)
    gemini_model: str | None = None
    llm_primary: str = "groq"
    llm_fallback: str = "gemini"
    llm_timeout_seconds: float = 20.0
    llm_max_retries: int = 1  # retries per provider for timeout/5xx/network only

    # --- backend & AI_AGENT_URL integration ---
    backend_api_url: str | None = None
    ai_agent_timeout_seconds: float = 15.0
    appointment_timezone: str = "America/New_York"

    # --- conversation behaviour ---
    max_history_messages: int = 12
    max_user_message_chars: int = 2000
    max_recommendations: int = 4
    max_slots_offered: int = 5
    slot_lookahead_days: int = 14
    # Backend `status` values that count as "available" per Agent 1 contract.
    available_statuses: tuple[str, ...] = ("available",)

    @classmethod
    def from_env(cls) -> "Settings":
        statuses = os.environ.get("AI_AVAILABLE_STATUSES", "available")
        return cls(
            groq_api_key=os.environ.get("GROQ_API_KEY") or None,
            groq_model=os.environ.get("GROQ_MODEL") or None,
            gemini_api_key=os.environ.get("GEMINI_API_KEY") or None,
            gemini_model=os.environ.get("GEMINI_MODEL") or None,
            llm_primary=os.environ.get("LLM_PRIMARY_PROVIDER", "groq").lower(),
            llm_fallback=os.environ.get("LLM_FALLBACK_PROVIDER", "gemini").lower(),
            llm_timeout_seconds=_float("LLM_TIMEOUT_SECONDS", 20.0),
            llm_max_retries=_int("LLM_MAX_RETRIES", 1),
            backend_api_url=(os.environ.get("BACKEND_API_URL") or os.environ.get("AGENT1_BASE_URL") or "").rstrip("/") or None,
            ai_agent_timeout_seconds=_float("AI_AGENT_TIMEOUT_SECONDS", 15.0),
            appointment_timezone=os.environ.get("APPOINTMENT_TIMEZONE", "America/New_York") or "America/New_York",
            max_history_messages=_int("AI_MAX_HISTORY_MESSAGES", 12),
            max_user_message_chars=_int("AI_MAX_USER_MESSAGE_CHARS", 2000),
            max_recommendations=_int("AI_MAX_RECOMMENDATIONS", 4),
            max_slots_offered=_int("AI_MAX_SLOTS_OFFERED", 5),
            slot_lookahead_days=_int("AI_SLOT_LOOKAHEAD_DAYS", 14),
            available_statuses=tuple(s.strip().lower() for s in statuses.split(",") if s.strip()),
        )
