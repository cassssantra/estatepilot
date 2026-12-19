"""Shared API dependencies."""

import hmac

from fastapi import Depends, Header, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.session import get_db

_bearer = HTTPBearer(auto_error=False)


def _unauthorized(message: str = "Authentication required.") -> AppError:
    return AppError(code="UNAUTHORIZED", message=message, status_code=status.HTTP_401_UNAUTHORIZED)


def require_admin(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Require a valid admin JWT (Authorization: Bearer <token>)."""
    if creds is None or creds.scheme.lower() != "bearer":
        raise _unauthorized()
    payload = decode_access_token(settings, creds.credentials)
    if payload is None:
        raise _unauthorized("Session expired or invalid. Please sign in again.")
    return payload


def require_crm_access(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    x_service_key: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Allow an admin JWT, or a trusted internal service presenting SERVICE_API_KEY."""
    if x_service_key and settings.SERVICE_API_KEY:
        if hmac.compare_digest(x_service_key.encode(), settings.SERVICE_API_KEY.encode()):
            return {"sub": "service", "role": "service"}
    return require_admin(creds, settings)


__all__ = ["get_db", "require_admin", "require_crm_access"]
