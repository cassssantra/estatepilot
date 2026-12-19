"""Application settings loaded from environment variables."""

from functools import lru_cache
import json
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for EstatePilot AI backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "EstatePilot AI Backend"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/estatepilot"

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    AI_AGENT_URL: str = ""
    AI_AGENT_TIMEOUT_SECONDS: int = 50

    # --- CRM admin authentication (fail-closed: empty values disable login) ---
    ADMIN_USERNAME: str = ""
    # Provide EITHER a PBKDF2 hash (recommended; see scripts/hash_password.py) OR a plain password (dev only).
    ADMIN_PASSWORD_HASH: str = ""
    ADMIN_PASSWORD: str = ""
    JWT_SECRET: str = ""  # >= 32 random chars, e.g. `python -c "import secrets;print(secrets.token_urlsafe(48))"`
    JWT_EXPIRE_MINUTES: int = 480
    # Shared secret for trusted internal services (the AI agent) calling /crm/* without a user login.
    SERVICE_API_KEY: str = ""

    APPOINTMENT_TIMEZONE: str = "America/New_York"
    APPOINTMENT_SLOT_DURATION_MINUTES: int = 60
    APPOINTMENT_DAY_START_HOUR: int = 9
    APPOINTMENT_DAY_END_HOUR: int = 18

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        """Support comma-separated strings or JSON arrays for CORS_ORIGINS."""
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        return ["http://localhost:5173", "http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
