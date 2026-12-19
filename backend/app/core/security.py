"""Password verification and JWT helpers for CRM admin authentication."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Any

import jwt

from app.core.config import Settings

_ALGORITHM = "HS256"
_PBKDF2_ITERATIONS = 310_000


def hash_password(password: str, *, iterations: int = _PBKDF2_ITERATIONS) -> str:
    """Return a self-describing PBKDF2-SHA256 hash: pbkdf2_sha256$iters$salt_b64$hash_b64."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return "pbkdf2_sha256${}${}${}".format(
        iterations, base64.b64encode(salt).decode(), base64.b64encode(digest).decode()
    )


def _verify_hash(password: str, stored: str) -> bool:
    try:
        scheme, iters, salt_b64, hash_b64 = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        expected = base64.b64decode(hash_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(salt_b64), int(iters))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def auth_configured(settings: Settings) -> bool:
    """Login works only when a username, a password (or hash) and a strong JWT secret are all set."""
    has_secret = len(settings.JWT_SECRET) >= 32
    has_password = bool(settings.ADMIN_PASSWORD_HASH or settings.ADMIN_PASSWORD)
    return bool(settings.ADMIN_USERNAME) and has_password and has_secret


def verify_admin_credentials(settings: Settings, username: str, password: str) -> bool:
    """Constant-time check of the submitted credentials against configuration."""
    user_ok = hmac.compare_digest(username.encode(), settings.ADMIN_USERNAME.encode())
    if settings.ADMIN_PASSWORD_HASH:
        pass_ok = _verify_hash(password, settings.ADMIN_PASSWORD_HASH)
    else:
        pass_ok = hmac.compare_digest(password.encode(), settings.ADMIN_PASSWORD.encode())
    return user_ok and pass_ok


def create_access_token(settings: Settings, username: str) -> tuple[str, int]:
    """Return (token, expires_in_seconds)."""
    expires = timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {"sub": username, "role": "admin", "iat": now, "exp": now + expires}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=_ALGORITHM), int(expires.total_seconds())


def decode_access_token(settings: Settings, token: str) -> dict[str, Any] | None:
    """Return the verified payload or None if invalid/expired."""
    if len(settings.JWT_SECRET) < 32:
        return None
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[_ALGORITHM])
    except jwt.PyJWTError:
        return None
    if payload.get("role") != "admin":
        return None
    return payload
