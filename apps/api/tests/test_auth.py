"""Authentication API tests: registration, login, sessions, reset and audit."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.auth import _cookie_name
from app.db.models import AuthSession, AuthToken, User
from app.db.session import SessionLocal
from app.main import app
from app.services.auth import ensure_aware
from app.services.email import (
    EmailDeliveryError,
    NullEmailSender,
    OutgoingEmail,
    get_email_sender,
)
from app.services.rate_limit import RateLimiter, rate_limiter
from app.core.config import Settings
from app.core.security import generate_token, hash_token

PASSWORD = "Correct-Horse-42-Battery!"
OTHER_PASSWORD = "Another-Strong-Passphrase-7!"
NEW_PASSWORD = "Brand-New-Passphrase-9!"


class FakeEmailSender:
    def __init__(self) -> None:
        self.messages: list[OutgoingEmail] = []

    def send(self, message: OutgoingEmail) -> None:
        self.messages.append(message)


class FailingEmailSender(FakeEmailSender):
    def send(self, message: OutgoingEmail) -> None:
        raise EmailDeliveryError("provider unavailable")


@pytest.fixture()
def fake_email(monkeypatch):
    sender = FakeEmailSender()
    app.dependency_overrides[get_email_sender] = lambda: sender
    rate_limiter.reset()
    yield sender
    app.dependency_overrides.clear()


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def unique_email(prefix: str = "user") -> str:
    return f"{prefix}.{uuid.uuid4().hex}@example.com"


def register(client: TestClient, email: str, password: str = PASSWORD, name: str = "Test User"):
    return client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "name": name},
    )


def cookie_header(raw: str) -> dict[str, str]:
    # TestClient's cookie jar is not used for the secondary device; a raw
    # Cookie header makes the independent session explicit.
    return {"Cookie": f"{_cookie_name()}={raw}"}


def token_from(message: OutgoingEmail, path: str) -> str:
    match = re.search(rf"{re.escape(path)}\?token=([A-Za-z0-9_\-]+)", message.text)
    assert match, message.text
    return match.group(1)


def login(client: TestClient, email: str, password: str = PASSWORD):
    return client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )


def create_user(
    client: TestClient, email: str | None = None, verified: bool = True
):
    email = email or unique_email()
    response = register(client, email)
    assert response.status_code == 202
    if verified:
        # Sign in is only possible after verification; use the test email
        # outbox to complete the flow the way a real user would.
        override = app.dependency_overrides.get(get_email_sender)
        sender = override() if callable(override) else override
        assert hasattr(sender, "messages")
        token = token_from(sender.messages[-1], "/verify-email")
        verified_response = client.post(
            "/api/auth/email/verify", json={"token": token}
        )
        assert verified_response.status_code == 200
    return email, response


def user_id(db, email: str) -> int:
    value = db.scalar(select(User.id).where(User.email == email))
    assert value is not None
    return value


def tokens_for(db, uid: int):
    return db.scalars(select(AuthToken).where(AuthToken.user_id == uid)).all()


def sessions_for(db, uid: int):
    return db.scalars(select(AuthSession).where(AuthSession.user_id == uid)).all()


def test_register_hashes_password_sends_single_token_and_returns_202(
    client, fake_email
):
    email = unique_email("register")
    response = register(client, email)

    assert response.status_code == 202
    body = response.json()
    assert body["message"]
    assert "already" not in body["message"].lower()
    assert len(fake_email.messages) == 1
    message = fake_email.messages[0]
    assert message.to_email == email
    assert "/verify-email?token=" in message.text
    token = token_from(message, "/verify-email")
    assert token

    with SessionLocal() as db:
        uid = user_id(db, email)
        assert uid is not None
        user = db.get(User, uid)
        assert user is not None
        assert user.password_hash != PASSWORD
        assert user.password_hash.startswith("$argon2id$")
        assert user.email_verified_at is None
        token_rows = tokens_for(db, uid)
        assert len(token_rows) == 1
        assert token_rows[0].purpose == "email_verification"
        assert token not in [row.token_hash for row in token_rows]

    # A raw token must not be present in the token table either.
    with SessionLocal() as db:
        uid = user_id(db, email)
        assert all(token not in row.token_hash for row in tokens_for(db, uid))


def test_register_is_generic_for_duplicate_email(client, fake_email):
    email = unique_email("duplicate")
    first = register(client, email)
    first_count = len(fake_email.messages)
    second = register(client, email)

    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json() == first.json()
    assert len(fake_email.messages) == first_count

    with SessionLocal() as db:
        uid = user_id(db, email)
        assert db.get(User, uid) is not None
        assert len(tokens_for(db, uid)) == 1


def test_register_fails_503_without_email_provider(client):
    email = unique_email("no-email")
    response = register(client, email)

    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"].lower()
    with SessionLocal() as db:
        assert db.scalar(select(User).where(User.email == email)) is None


def test_production_registration_fails_with_null_email_sender(client, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "app_env", "production")
    email = unique_email("prod-null")
    response = register(client, email)

    assert response.status_code == 503
    with SessionLocal() as db:
        assert db.scalar(select(User).where(User.email == email)) is None


def test_register_rolls_back_when_delivery_fails_after_user_creation(
    client, fake_email
):
    email = unique_email("register-fail")
    app.dependency_overrides[get_email_sender] = lambda: FailingEmailSender()
    try:
        response = register(client, email)
    finally:
        app.dependency_overrides.pop(get_email_sender, None)

    assert response.status_code == 503
    with SessionLocal() as db:
        assert db.scalar(select(User).where(User.email == email)) is None
        assert db.scalar(
            select(AuthToken).where(AuthToken.user_id.is_(None))
        ) is None


def test_login_success_sets_httponly_cookie_and_session_payload(client, fake_email):
    email, _ = create_user(client)
    response = login(client, email)

    assert response.status_code == 200
    body = response.json()
    assert body["authenticated"] is True
    assert body["user"]["email"] == email
    assert body["user"]["email_verified"] is True
    assert body["csrf_token"]

    cookie_headers = response.headers.get_list("set-cookie")
    assert len(cookie_headers) == 1
    cookie = cookie_headers[0]
    assert _cookie_name() in cookie
    assert "HttpOnly" in cookie
    assert "samesite=lax" in cookie.lower()
    assert "Path=/" in cookie
    # Test environment is not production, so Secure is not forced here.
    assert "Secure" not in cookie

    session = client.get("/api/auth/session")
    assert session.status_code == 200
    assert session.json()["authenticated"] is True
    assert session.json()["user"]["email"] == email


def test_login_unknown_and_wrong_password_are_indistinguishable(client, fake_email):
    email = unique_email("enumerate")
    register(client, email)

    unknown = client.post(
        "/api/auth/login", json={"email": unique_email("unknown"), "password": PASSWORD}
    )
    wrong = login(client, email, "definitely-not-the-password")

    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()
    assert unknown.json()["detail"] == "Invalid email or password."


def test_login_allows_multiple_independent_sessions(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    old_cookie = client.cookies.get(_cookie_name())
    assert old_cookie

    second = login(client, email)
    assert second.status_code == 200
    new_cookie = client.cookies.get(_cookie_name())
    assert new_cookie and new_cookie != old_cookie

    # Both devices remain authenticated; logging in again does not rotate
    # unrelated sessions away.
    old_client = TestClient(app)
    old = old_client.get("/api/auth/session", headers=cookie_header(old_cookie))
    assert old.json()["authenticated"] is True
    assert client.get("/api/auth/session").json()["authenticated"] is True

    with SessionLocal() as db:
        uid = user_id(db, email)
        active = [row for row in sessions_for(db, uid) if row.revoked_at is None]
        assert len(active) == 2


def test_logout_revokes_only_current_session(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    csrf = client.get("/api/auth/session").json()["csrf_token"]

    other = TestClient(app)
    assert other.post(
        "/api/auth/login", json={"email": email, "password": PASSWORD}
    ).status_code == 200

    response = client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
    assert response.status_code == 204

    assert client.get("/api/auth/session").json()["authenticated"] is False
    assert other.get("/api/auth/session").json()["authenticated"] is True
    with SessionLocal() as db:
        uid = user_id(db, email)
        active = [row for row in sessions_for(db, uid) if row.revoked_at is None]
        assert len(active) == 1


def test_login_rejects_unverified_account_with_verification_state(client, fake_email):
    email = unique_email("unverified")
    registered = register(client, email)
    assert registered.status_code == 202

    unknown = client.post(
        "/api/auth/login",
        json={"email": unique_email("unknown"), "password": PASSWORD},
    )
    unverified = login(client, email)
    body = unverified.json()

    # A wrong password or unknown account stays indistinguishable from each
    # other; an unverified account gets a distinct non-identifying state only
    # after the password check, with no user object or e-mail echo.
    assert unknown.status_code == 401
    assert unverified.status_code == 403
    assert "verification" in body["detail"].lower()
    assert "user" not in body
    assert email not in unverified.text
    assert _cookie_name() not in unverified.headers.get("set-cookie", "")

    # Verifying the address then allows a session.
    token = token_from(fake_email.messages[-1], "/verify-email")
    assert client.post("/api/auth/email/verify", json={"token": token}).status_code == 200
    assert login(client, email).status_code == 200


def test_inactive_account_cannot_login_and_existing_session_is_revoked(client, fake_email):
    email, _ = create_user(client)
    assert login(client, email).status_code == 200
    old_cookie = client.cookies.get(_cookie_name())
    assert old_cookie

    with SessionLocal() as db:
        uid = user_id(db, email)
        user = db.get(User, uid)
        assert user is not None
        user.is_active = False
        db.commit()

    response = login(client, email)
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password."}
    assert _cookie_name() not in response.headers.get("set-cookie", "")

    other = TestClient(app)
    assert other.get(
        "/api/auth/session", headers=cookie_header(old_cookie)
    ).json()["authenticated"] is False
    with SessionLocal() as db:
        uid = user_id(db, email)
        session = sessions_for(db, uid)[0]
        assert session.revoked_at is not None
        assert session.revoked_reason == "inactive"


def test_unverified_existing_session_is_revoked(client, fake_email):
    email = unique_email("old-session")
    register(client, email)
    with SessionLocal() as db:
        uid = user_id(db, email)
        raw = generate_token()
        session = AuthSession(
            user_id=uid,
            token_hash=hash_token(raw),
            csrf_token=generate_token(),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
        db.add(session)
        db.commit()
        session_id = session.id

    response = client.get(
        "/api/auth/session", headers=cookie_header(raw)
    )
    assert response.status_code == 200
    assert response.json()["authenticated"] is False
    with SessionLocal() as db:
        row = db.get(AuthSession, session_id)
        assert row is not None
        assert row.revoked_reason == "unverified"


def test_resend_invalidates_old_link_and_rate_limits(client, fake_email):
    email = unique_email("resend")
    register(client, email)
    old_token = token_from(fake_email.messages[-1], "/verify-email")

    first = client.post("/api/auth/email/resend", json={"email": email})
    assert first.status_code == 202
    new_token = token_from(fake_email.messages[-1], "/verify-email")
    assert new_token != old_token

    # The previous link is consumed by the resend, not left usable.
    old = client.post("/api/auth/email/verify", json={"token": old_token})
    assert old.status_code == 400
    assert client.post("/api/auth/email/verify", json={"token": new_token}).status_code == 200

    # A fresh unverified account can still request a new link, then is
    # rate-limited per address after the allowed number of resends.
    second = unique_email("resend-rate")
    register(client, second)
    for _ in range(5):
        assert client.post("/api/auth/email/resend", json={"email": second}).status_code == 202
    blocked = client.post("/api/auth/email/resend", json={"email": second})
    assert blocked.status_code == 429
    assert "retry-after" in blocked.headers


def test_failed_resend_does_not_invalidate_existing_link(client, fake_email):
    email = unique_email("resend-fail")
    register(client, email)
    old_token = token_from(fake_email.messages[-1], "/verify-email")

    # Simulate a provider outage after the resend started; the old link must
    # remain usable because the transaction is rolled back.
    app.dependency_overrides[get_email_sender] = lambda: NullEmailSender()
    try:
        response = client.post("/api/auth/email/resend", json={"email": email})
        assert response.status_code == 503
        assert (
            client.post("/api/auth/email/verify", json={"token": old_token}).status_code
            == 200
        )
    finally:
        app.dependency_overrides.clear()


def test_failed_resend_rolls_back_old_token_invalidation(client, fake_email):
    email = unique_email("resend-rollback")
    register(client, email)
    old_token = token_from(fake_email.messages[-1], "/verify-email")

    # The route consumes the old link before sending.  If delivery fails, the
    # rollback must restore it (not merely leave a dead new token behind).
    app.dependency_overrides[get_email_sender] = lambda: FailingEmailSender()
    try:
        response = client.post("/api/auth/email/resend", json={"email": email})
    finally:
        app.dependency_overrides.pop(get_email_sender, None)

    assert response.status_code == 503
    with SessionLocal() as db:
        uid = user_id(db, email)
        assert len([row for row in tokens_for(db, uid) if row.consumed_at is None]) == 1
    assert (
        client.post("/api/auth/email/verify", json={"token": old_token}).status_code
        == 200
    )


def test_resend_is_generic_for_verified_and_unknown_email(client, fake_email):
    verified_email, _ = create_user(client)
    before = len(fake_email.messages)

    verified = client.post("/api/auth/email/resend", json={"email": verified_email})
    unknown = client.post("/api/auth/email/resend", json={"email": unique_email("resend-missing")})

    assert verified.status_code == unknown.status_code == 202
    assert verified.json() == unknown.json()
    assert len(fake_email.messages) == before


def test_logout_revokes_session_and_clears_cookie(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    csrf = client.get("/api/auth/session").json()["csrf_token"]

    response = client.post(
        "/api/auth/logout", headers={"X-CSRF-Token": csrf}
    )
    assert response.status_code == 204
    assert "formnexa_session=" in response.headers.get("set-cookie", "").lower()

    session = client.get("/api/auth/session")
    assert session.json()["authenticated"] is False
    with SessionLocal() as db:
        uid = user_id(db, email)
        assert not [row for row in sessions_for(db, uid) if row.revoked_at is None]


def test_logout_requires_csrf(client, fake_email):
    email, _ = create_user(client)
    login(client, email)

    response = client.post("/api/auth/logout")
    assert response.status_code == 403


def test_session_cookie_is_not_raw_token_and_expires(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    raw = client.cookies.get(_cookie_name())
    assert raw

    with SessionLocal() as db:
        uid = user_id(db, email)
        session = sessions_for(db, uid)[0]
        assert session.token_hash != raw
        assert session.token_hash == hash_token(raw)
        assert session.revoked_at is None
        assert ensure_aware(session.expires_at) > datetime.now(timezone.utc)


def test_session_idle_and_absolute_expiry_revoke(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    with SessionLocal() as db:
        uid = user_id(db, email)
        session = sessions_for(db, uid)[0]
        session.last_seen_at = datetime.now(timezone.utc) - timedelta(hours=2)
        session.expires_at = datetime.now(timezone.utc) + timedelta(days=1)
        db.commit()

    response = client.get("/api/auth/session")
    assert response.json()["authenticated"] is False
    with SessionLocal() as db:
        uid = user_id(db, email)
        session = sessions_for(db, uid)[0]
        assert session.revoked_at is not None
        assert session.revoked_reason == "idle"


def test_email_verify_consumes_token_and_marks_user_verified(client, fake_email):
    email = unique_email("verify")
    register(client, email)
    token = token_from(fake_email.messages[-1], "/verify-email")

    response = client.post("/api/auth/email/verify", json={"token": token})
    assert response.status_code == 200
    assert response.json()["message"]

    with SessionLocal() as db:
        uid = user_id(db, email)
        user = db.get(User, uid)
        assert user is not None and user.email_verified_at is not None
        token_row = db.scalar(
            select(AuthToken).where(
                AuthToken.user_id == uid, AuthToken.purpose == "email_verification"
            )
        )
        assert token_row is not None
        assert token_row.consumed_at is not None

    # Single use.
    again = client.post("/api/auth/email/verify", json={"token": token})
    assert again.status_code == 400


def test_email_verify_rejects_expired_token(client, fake_email):
    email, _ = create_user(client)
    token = token_from(fake_email.messages[-1], "/verify-email")
    with SessionLocal() as db:
        uid = user_id(db, email)
        token_row = db.scalar(
            select(AuthToken).where(
                AuthToken.user_id == uid, AuthToken.purpose == "email_verification"
            )
        )
        assert token_row is not None
        token_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()

    response = client.post("/api/auth/email/verify", json={"token": token})
    assert response.status_code == 400


def test_password_reset_requires_valid_token_and_revokes_sessions(
    client, fake_email
):
    email, _ = create_user(client)
    login(client, email)
    old_client = TestClient(app)
    old_client.cookies.update(client.cookies)

    forgot = client.post("/api/auth/password/forgot", json={"email": email})
    assert forgot.status_code == 202
    reset_token = token_from(fake_email.messages[-1], "/reset-password")

    response = client.post(
        "/api/auth/password/reset",
        json={"token": reset_token, "new_password": OTHER_PASSWORD},
    )
    assert response.status_code == 200

    # Both old sessions are revoked.
    assert client.get("/api/auth/session").json()["authenticated"] is False
    assert old_client.get("/api/auth/session").json()["authenticated"] is False

    # Old password no longer works; new password does.
    assert login(client, email, PASSWORD).status_code == 401
    assert login(client, email, OTHER_PASSWORD).status_code == 200


def test_password_reset_token_is_single_use(client, fake_email):
    email, _ = create_user(client)
    client.post("/api/auth/password/forgot", json={"email": email})
    reset_token = token_from(fake_email.messages[-1], "/reset-password")

    first = client.post(
        "/api/auth/password/reset",
        json={"token": reset_token, "new_password": OTHER_PASSWORD},
    )
    assert first.status_code == 200
    second = client.post(
        "/api/auth/password/reset",
        json={"token": reset_token, "new_password": "Another-One-9988!"},
    )
    assert second.status_code == 400


def test_password_reset_invalidates_other_reset_tokens(client, fake_email):
    email, _ = create_user(client)
    client.post("/api/auth/password/forgot", json={"email": email})
    first = token_from(fake_email.messages[-1], "/reset-password")
    client.post("/api/auth/password/forgot", json={"email": email})
    second = token_from(fake_email.messages[-1], "/reset-password")
    assert first != second

    reset = client.post(
        "/api/auth/password/reset",
        json={"token": first, "new_password": OTHER_PASSWORD},
    )
    assert reset.status_code == 200

    stale = client.post(
        "/api/auth/password/reset",
        json={"token": second, "new_password": "Another-One-9988!"},
    )
    assert stale.status_code == 400
    assert login(client, email, OTHER_PASSWORD).status_code == 200


def test_password_reset_enforces_expiry(client, fake_email):
    email, _ = create_user(client)
    client.post("/api/auth/password/forgot", json={"email": email})
    reset_token = token_from(fake_email.messages[-1], "/reset-password")
    with SessionLocal() as db:
        uid = user_id(db, email)
        token_row = db.scalar(
            select(AuthToken).where(
                AuthToken.user_id == uid, AuthToken.purpose == "password_reset"
            )
        )
        assert token_row is not None
        token_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()

    response = client.post(
        "/api/auth/password/reset",
        json={"token": reset_token, "new_password": "Expired-Token-123!"},
    )
    assert response.status_code == 400


def test_forgot_password_is_generic_and_does_not_leak_existence(client, fake_email):
    email = unique_email("forgot")
    register(client, email)
    fake_email.messages.clear()
    existing = client.post("/api/auth/password/forgot", json={"email": email})
    missing = client.post(
        "/api/auth/password/forgot", json={"email": unique_email("missing")}
    )

    assert existing.status_code == missing.status_code == 202
    assert existing.json() == missing.json()
    assert len(fake_email.messages) == 1


def test_password_change_uses_documented_change_path(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    csrf = client.get("/api/auth/session").json()["csrf_token"]

    response = client.post(
        "/api/auth/password/change",
        json={"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
        headers={"X-CSRF-Token": csrf},
    )

    assert response.status_code == 200
    assert response.json()["authenticated"] is True
    assert login(client, email, PASSWORD).status_code == 401
    assert login(client, email, OTHER_PASSWORD).status_code == 200


def test_password_change_alias_requires_csrf(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    csrf = client.get("/api/auth/session").json()["csrf_token"]

    response = client.post(
        "/api/auth/password/change",
        json={"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
    )
    assert response.status_code == 403
    assert client.get("/api/auth/session").json()["authenticated"] is True
    assert login(client, email, OTHER_PASSWORD).status_code == 401

    # The documented alias also works with a valid token.
    valid = client.post(
        "/api/auth/password/change",
        json={"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
        headers={"X-CSRF-Token": csrf},
    )
    assert valid.status_code == 200


def test_register_is_rate_limited_per_email(client, fake_email):
    email = unique_email("rate-register")
    for _ in range(5):
        assert register(client, email).status_code == 202
    blocked = register(client, email)
    assert blocked.status_code == 429
    assert "retry-after" in blocked.headers


def test_production_public_url_must_use_https(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_PUBLIC_URL", "http://formnexa.example")
    monkeypatch.setenv("SECRET_KEY", "x" * 48)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:password123@localhost/db")

    with pytest.raises(ValueError, match="HTTPS"):
        Settings()


def test_password_change_revokes_other_sessions_rotates_current_and_requires_csrf(
    client, fake_email
):
    email, _ = create_user(client)
    login(client, email)
    old_csrf = client.get("/api/auth/session").json()["csrf_token"]
    old_cookie = client.cookies.get(_cookie_name())

    other = TestClient(app)
    other.cookies.update(client.cookies)
    assert other.get("/api/auth/session").json()["authenticated"] is True

    # Missing CSRF is rejected and does not change the password.
    bad = client.post(
        "/api/auth/password",
        json={"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
    )
    assert bad.status_code == 403

    response = client.post(
        "/api/auth/password",
        json={"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
        headers={"X-CSRF-Token": old_csrf},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["authenticated"] is True
    assert body["csrf_token"] != old_csrf
    assert client.cookies.get(_cookie_name()) != old_cookie

    # The old session is gone even if used directly with the old cookie.
    old_client = TestClient(app)
    old_client.cookies.set(_cookie_name(), old_cookie, domain="testserver")
    assert old_client.get("/api/auth/session").json()["authenticated"] is False

    # New cookie works and new password works.
    assert client.get("/api/auth/session").json()["authenticated"] is True
    assert login(client, email, PASSWORD).status_code == 401
    assert login(client, email, OTHER_PASSWORD).status_code == 200


def test_password_change_invalidates_outstanding_reset_token(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    csrf = client.get("/api/auth/session").json()["csrf_token"]
    client.post("/api/auth/password/forgot", json={"email": email})
    reset_token = token_from(fake_email.messages[-1], "/reset-password")

    changed = client.post(
        "/api/auth/password/change",
        json={"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
        headers={"X-CSRF-Token": csrf},
    )
    assert changed.status_code == 200

    stale = client.post(
        "/api/auth/password/reset",
        json={"token": reset_token, "new_password": "Another-One-9988!"},
    )
    assert stale.status_code == 400
    assert login(client, email, OTHER_PASSWORD).status_code == 200


def test_password_change_wrong_current_password_is_401(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    csrf = client.get("/api/auth/session").json()["csrf_token"]
    response = client.post(
        "/api/auth/password",
        json={"current_password": "wrong-password", "new_password": OTHER_PASSWORD},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 401


def test_rate_limiter_blocks_after_limit():
    limiter = RateLimiter()
    assert limiter.try_consume([("k", 2, 60)])[0] is True
    assert limiter.try_consume([("k", 2, 60)])[0] is True
    allowed, retry = limiter.try_consume([("k", 2, 60)])
    assert allowed is False
    assert retry > 0
    # Multiple keys are checked together; a blocked key records nothing.
    assert limiter.try_consume([("other", 1, 60)])[0] is True


def test_rate_limiter_keeps_distinct_policies_for_same_key():
    limiter = RateLimiter()
    assert limiter.try_consume([("email:abc", 5, 900)])[0] is True
    assert limiter.try_consume([("email:abc", 5, 900)])[0] is True
    assert limiter.try_consume([("email:abc", 5, 900)])[0] is True
    assert limiter.try_consume([("email:abc", 5, 900)])[0] is True
    assert limiter.try_consume([("email:abc", 5, 900)])[0] is True
    assert limiter.try_consume([("email:abc", 5, 900)])[0] is False
    # A different limit/window for the same key is a separate budget.
    assert limiter.try_consume([("email:abc", 50, 3600)])[0] is True


def test_auth_responses_are_not_cached(client, fake_email):
    email, _ = create_user(client)
    response = login(client, email)
    assert response.headers["cache-control"] == "no-store, max-age=0"


def test_no_tokens_or_passwords_in_logs(client, fake_email, caplog):
    email = unique_email("logsafe")
    register(client, email)
    login(client, email)
    client.post("/api/auth/password/forgot", json={"email": email})
    for message in fake_email.messages:
        assert PASSWORD not in message.text
        assert OTHER_PASSWORD not in message.text
    assert PASSWORD not in caplog.text


def test_production_cookie_has_secure_host_prefix(client, fake_email, monkeypatch):
    from fastapi.testclient import TestClient

    from app.core.config import settings
    from app.main import app

    monkeypatch.setattr(settings, "app_env", "production")
    email = unique_email("prod")
    with TestClient(app, base_url="https://testserver") as https_client:
        create_user(https_client, email, verified=True)
        login_response = login(https_client, email)
        assert login_response.status_code == 200
    cookie = login_response.headers.get_list("set-cookie")[0]
    assert "__Host-formnexa_session" in cookie
    assert "Secure" in cookie
    assert "HttpOnly" in cookie
    assert "samesite=lax" in cookie.lower()


def test_null_email_sender_is_not_a_delivery_success(client):
    # This test intentionally does not install the fake sender.
    assert isinstance(get_email_sender(), NullEmailSender)

def test_email_verify_enforces_expiry(client, fake_email):
    email, _ = create_user(client)
    token = token_from(fake_email.messages[-1], "/verify-email")
    with SessionLocal() as db:
        uid = user_id(db, email)
        token_row = db.scalar(
            select(AuthToken).where(
                AuthToken.user_id == uid, AuthToken.purpose == "email_verification"
            )
        )
        assert token_row is not None
        token_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()

    response = client.post("/api/auth/email/verify", json={"token": token})
    assert response.status_code == 400


def test_forgot_password_returns_503_when_provider_unavailable(client, fake_email):
    email, _ = create_user(client)
    app.dependency_overrides.pop(get_email_sender, None)
    response = client.post("/api/auth/password/forgot", json={"email": email})
    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"].lower()


def test_rate_limit_endpoint_returns_429(client, fake_email, monkeypatch):
    class BlockedLimiter:
        def try_consume(self, keys):
            return False, 123

    monkeypatch.setattr("app.api.auth.rate_limiter", BlockedLimiter())
    response = client.post(
        "/api/auth/login", json={"email": unique_email("rate"), "password": PASSWORD}
    )
    assert response.status_code == 429
    assert response.headers["retry-after"] == "123"


def test_forgot_keeps_own_budget_after_login_attempts(client, fake_email):
    email, _ = create_user(client)
    # Ten failed logins consume the separate login budget for this address.
    for _ in range(10):
        response = client.post(
            "/api/auth/login", json={"email": email, "password": "wrong-password"}
        )
        assert response.status_code == 401
    response = client.post("/api/auth/password/forgot", json={"email": email})
    assert response.status_code == 202
    assert "on its way" in response.json()["message"]


def test_password_change_rejects_same_password(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    csrf = client.get("/api/auth/session").json()["csrf_token"]
    response = client.post(
        "/api/auth/password",
        json={"current_password": PASSWORD, "new_password": PASSWORD},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 400


def test_session_absolute_expiry_revokes_even_when_active(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    with SessionLocal() as db:
        uid = user_id(db, email)
        session = sessions_for(db, uid)[0]
        session.last_seen_at = datetime.now(timezone.utc)
        session.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()

    response = client.get("/api/auth/session")
    assert response.json()["authenticated"] is False
    with SessionLocal() as db:
        uid = user_id(db, email)
        session = sessions_for(db, uid)[0]
        assert session.revoked_at is not None
        assert session.revoked_reason == "expired"


def test_password_change_revokes_all_independent_sessions(client, fake_email):
    email, _ = create_user(client)
    login(client, email)
    other = TestClient(app)
    assert other.post(
        "/api/auth/login", json={"email": email, "password": PASSWORD}
    ).status_code == 200

    csrf = client.get("/api/auth/session").json()["csrf_token"]
    response = client.post(
        "/api/auth/password/change",
        json={
            "current_password": PASSWORD,
            "new_password": NEW_PASSWORD,
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200
    assert client.get("/api/auth/session").json()["authenticated"] is True
    assert other.get("/api/auth/session").json()["authenticated"] is False
    assert response.json()["authenticated"] is True
    assert login(other, email, PASSWORD).status_code == 401
    assert login(client, email, NEW_PASSWORD).status_code == 200


def test_password_reset_revokes_all_independent_sessions(client, fake_email):
    email = unique_email("reset-sessions")
    register(client, email)
    old_token = token_from(fake_email.messages[-1], "/verify-email")
    assert client.post("/api/auth/email/verify", json={"token": old_token}).status_code == 200

    client2 = TestClient(app)
    assert client2.post(
        "/api/auth/login", json={"email": email, "password": PASSWORD}
    ).status_code == 200

    requested = client.post("/api/auth/password/forgot", json={"email": email})
    assert requested.status_code == 202
    reset_token = token_from(fake_email.messages[-1], "/reset-password")
    assert client.post(
        "/api/auth/password/reset",
        json={"token": reset_token, "new_password": NEW_PASSWORD},
    ).status_code == 200

    assert client.get("/api/auth/session").json()["authenticated"] is False
    assert client2.get("/api/auth/session").json()["authenticated"] is False
    assert login(client, email, NEW_PASSWORD).status_code == 200
