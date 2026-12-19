"""Admin authentication endpoints for the CRM."""

from collections import defaultdict, deque
import time

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from app.api.deps import require_admin
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import auth_configured, create_access_token, verify_admin_credentials

router = APIRouter(prefix="/auth", tags=["Auth"])

# Simple in-memory brute-force guard: max failures per client IP per window.
# (Per-process only; use a shared store such as Redis if you run multiple instances.)
_MAX_FAILURES = 5
_WINDOW_SECONDS = 300
_failures: dict[str, deque[float]] = defaultdict(deque)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _recent_failures(ip: str) -> deque[float]:
    q = _failures[ip]
    cutoff = time.monotonic() - _WINDOW_SECONDS
    while q and q[0] < cutoff:
        q.popleft()
    return q


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str


class MeResponse(BaseModel):
    username: str
    role: str


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, settings: Settings = Depends(get_settings)) -> TokenResponse:
    """Exchange admin username/password for a bearer token."""
    if not auth_configured(settings):
        raise AppError(
            code="AUTH_NOT_CONFIGURED",
            message="Admin login is not configured on the server.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    ip = _client_ip(request)
    recent = _recent_failures(ip)
    if len(recent) >= _MAX_FAILURES:
        raise AppError(
            code="TOO_MANY_ATTEMPTS",
            message="Too many failed sign-in attempts. Try again in a few minutes.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    if not verify_admin_credentials(settings, body.username, body.password):
        recent.append(time.monotonic())
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Incorrect username or password.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    _failures.pop(ip, None)
    token, expires_in = create_access_token(settings, settings.ADMIN_USERNAME)
    return TokenResponse(access_token=token, expires_in=expires_in, username=settings.ADMIN_USERNAME)


@router.get("/me", response_model=MeResponse)
def me(payload: dict = Depends(require_admin)) -> MeResponse:
    """Return the signed-in admin (used by the CRM to validate a stored token)."""
    return MeResponse(username=str(payload.get("sub")), role=str(payload.get("role")))
