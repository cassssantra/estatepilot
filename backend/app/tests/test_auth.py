"""Tests for CRM admin authentication."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
import jwt

from app.core.config import get_settings
from app.core.security import hash_password
from app.tests.conftest import TEST_ADMIN_PASSWORD, TEST_ADMIN_USER, TEST_SERVICE_KEY

LOGIN = "/api/v1/auth/login"
CRM_PATHS = [
    "/api/v1/crm/dashboard/overview",
    "/api/v1/crm/leads",
    "/api/v1/crm/conversations",
    "/api/v1/crm/properties",
    "/api/v1/crm/appointments",
]


def _login(c: TestClient, user: str = TEST_ADMIN_USER, pw: str = TEST_ADMIN_PASSWORD):
    return c.post(LOGIN, json={"username": user, "password": pw})


def test_crm_requires_authentication(anon_client: TestClient) -> None:
    for path in CRM_PATHS:
        resp = anon_client.get(path)
        assert resp.status_code == 401, path
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"


def test_public_customer_endpoints_stay_open(anon_client: TestClient) -> None:
    assert anon_client.get("/api/v1/properties").status_code == 200
    assert anon_client.get("/api/v1/health").status_code == 200


def test_login_success_then_access_crm(anon_client: TestClient) -> None:
    resp = _login(anon_client)
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer" and body["username"] == TEST_ADMIN_USER
    headers = {"Authorization": f"Bearer {body['access_token']}"}
    assert anon_client.get("/api/v1/crm/leads", headers=headers).status_code == 200
    me = anon_client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["username"] == TEST_ADMIN_USER


def test_login_rejects_bad_credentials(anon_client: TestClient) -> None:
    for user, pw in [(TEST_ADMIN_USER, "wrong"), ("nobody", TEST_ADMIN_PASSWORD)]:
        resp = _login(anon_client, user, pw)
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_is_rate_limited(anon_client: TestClient) -> None:
    for _ in range(5):
        assert _login(anon_client, pw="bad").status_code == 401
    blocked = _login(anon_client)  # even the correct password is refused while locked out
    assert blocked.status_code == 429


def test_invalid_and_expired_tokens_rejected(anon_client: TestClient) -> None:
    s = get_settings()
    assert anon_client.get("/api/v1/crm/leads", headers={"Authorization": "Bearer garbage"}).status_code == 401
    expired = jwt.encode(
        {"sub": "x", "role": "admin", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        s.JWT_SECRET,
        algorithm="HS256",
    )
    assert anon_client.get("/api/v1/crm/leads", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    forged = jwt.encode(
        {"sub": "x", "role": "admin", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        "y" * 48,
        algorithm="HS256",
    )
    assert anon_client.get("/api/v1/crm/leads", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_service_key_grants_crm_access(anon_client: TestClient) -> None:
    ok = anon_client.get("/api/v1/crm/leads", headers={"X-Service-Key": TEST_SERVICE_KEY})
    assert ok.status_code == 200
    bad = anon_client.get("/api/v1/crm/leads", headers={"X-Service-Key": "nope"})
    assert bad.status_code == 401


def test_password_hash_supported(anon_client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", hash_password("a-very-long-password", iterations=1000))
    get_settings.cache_clear()
    assert _login(anon_client, pw="a-very-long-password").status_code == 200
    assert _login(anon_client, pw=TEST_ADMIN_PASSWORD).status_code == 401


def test_fail_closed_when_not_configured(anon_client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "")
    monkeypatch.setenv("SERVICE_API_KEY", "")
    get_settings.cache_clear()
    assert _login(anon_client).status_code == 503
    assert anon_client.get("/api/v1/crm/leads").status_code == 401
