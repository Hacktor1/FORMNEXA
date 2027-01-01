import pytest
from sqlalchemy import select

from app.api import google_login as google
from app.db.models import User
from app.db.session import SessionLocal

start = "/api/auth/google/challenge"
login = "/api/auth/google"
origin = {"Origin": "http://localhost:3000"}


def prepare(c, monkeypatch, **changes):
    monkeypatch.setattr(google.settings, "google_client_id", "client.apps.googleusercontent.com")
    r = c.post(start, headers=origin)
    assert r.status_code == 200
    claims = dict(sub="example-subject", email="isolated.person@gmail.com", email_verified=True,
                  name="Example", aud=google.settings.google_client_id,
                  iss="https://accounts.google.com", nonce=r.json()["nonce"])
    claims.update(changes)
    monkeypatch.setattr(google, "_verify", lambda value: claims)


def submit(c):
    return c.post(login, headers=origin, json={"credential": "fixture"})


def test_disabled_and_cross_origin(content_client, content_fake_email, monkeypatch):
    c = content_client
    monkeypatch.setattr(google.settings, "google_client_id", "")
    assert c.post(start, headers=origin).json() == {"enabled": False}
    assert submit(c).status_code == 404
    monkeypatch.setattr(google.settings, "google_client_id", "configured")
    assert c.post(start, headers={"Origin": "https://invalid.example"}).status_code == 403
    assert submit(c).status_code == 401


def test_google_creates_single_identity_and_normal_revocable_session(content_client, content_fake_email, monkeypatch):
    c = content_client
    prepare(c, monkeypatch)
    saved = c.cookies.get(google._cookie())
    response = submit(c)
    assert response.status_code == 200
    user_id = response.json()["user"]["id"]
    assert c.get("/api/auth/session").json()["authenticated"]
    assert c.post("/api/auth/logout").status_code == 403
    assert c.post("/api/auth/logout", headers={"X-CSRF-Token": response.json()["csrf_token"]}).status_code == 204
    c.cookies.set(google._cookie(), saved)
    assert submit(c).status_code == 401
    c.cookies.clear()
    prepare(c, monkeypatch, sub="different-subject")
    assert submit(c).status_code == 409
    prepare(c, monkeypatch)
    assert submit(c).json()["user"]["id"] == user_id
    with SessionLocal() as db:
        db.scalar(select(User).where(User.id == user_id)).is_active = False
        db.commit()
    c.cookies.clear()
    prepare(c, monkeypatch)
    assert submit(c).status_code == 401


@pytest.mark.parametrize("changes", [
    {"nonce": "other"}, {"iss": "invalid"}, {"aud": "other"}, {"sub": ""},
    {"email_verified": False}, {"email": "non-authoritative@example.org"},
])
def test_invalid_identity(content_client, content_fake_email, monkeypatch, changes):
    prepare(content_client, monkeypatch, **changes)
    assert submit(content_client).status_code == 401


def test_google_verifier_rejects_invalid_tokens_without_network(monkeypatch):
    def certs(self, url, method, timeout):
        assert timeout == 6 and url.startswith("https://www.googleapis.com/")
        return type("Reply", (), {"status": 200, "data": b"{}"})()
    monkeypatch.setattr(google.GoogleRequest, "__call__", certs)
    with pytest.raises((ValueError, google.GoogleAuthError)):
        google._verify("invalid")
