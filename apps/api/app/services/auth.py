"""Authentication primitives: sessions, single-use tokens and audit rows.

The router owns HTTP concerns (cookies, responses, rate-limit checks).  This
module owns the database invariants: opaque tokens are hashed, sessions are
checked against idle/absolute expiry, and audit rows are append-only.
"""
from __future__ import annotations

import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import generate_token, hash_token
from app.db.models import AuthAuditEvent, AuthSession, AuthToken, User


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_aware(value: datetime | None) -> datetime | None:
    """SQLite returns naive UTC datetimes even with ``timezone=True``."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _client_ip(request) -> str | None:
    return request.client.host if request.client else None


def _user_agent(request) -> str | None:
    value = request.headers.get("user-agent")
    return value[:512] if value else None


def record_audit(
    db: Session,
    event_type: str,
    *,
    user_id: int | None = None,
    request=None,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuthAuditEvent(
            user_id=user_id,
            event_type=event_type,
            ip_address=_client_ip(request),
            user_agent=_user_agent(request),
            details=json.dumps(details or {}, ensure_ascii=False),
        )
    )


def create_session(
    db: Session, user: User, request
) -> tuple[AuthSession, str]:
    now = utcnow()
    raw_token = generate_token()
    session = AuthSession(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        csrf_token=generate_token(),
        ip_address=_client_ip(request),
        user_agent=_user_agent(request),
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(hours=settings.session_absolute_hours),
    )
    db.add(session)
    db.flush()
    return session, raw_token


def find_session(db: Session, raw_token: str) -> tuple[AuthSession, User] | None:
    now = utcnow()
    stmt = (
        select(AuthSession, User)
        .join(User, AuthSession.user_id == User.id)
        .where(
            AuthSession.token_hash == hash_token(raw_token),
            AuthSession.revoked_at.is_(None),
        )
    )
    row = db.execute(stmt).first()
    if row is None:
        return None
    session, user = row
    expires = ensure_aware(session.expires_at)
    last_seen = ensure_aware(session.last_seen_at)
    if not user.is_active:
        session.revoked_at = now
        session.revoked_reason = "inactive"
        db.commit()
        return None
    if user.email_verified_at is None:
        # Registration creates unverified accounts.  They must never obtain
        # or keep an authenticated session, including sessions issued before
        # the verification policy was introduced.
        session.revoked_at = now
        session.revoked_reason = "unverified"
        db.commit()
        return None
    if expires is None or expires <= now:
        session.revoked_at = now
        session.revoked_reason = "expired"
        db.commit()
        return None
    if last_seen is None or now - last_seen > timedelta(
        minutes=settings.session_idle_minutes
    ):
        session.revoked_at = now
        session.revoked_reason = "idle"
        db.commit()
        return None

    # Sliding idle expiry, bounded by the absolute lifetime.
    session.last_seen_at = now
    session.expires_at = min(expires, now + timedelta(minutes=settings.session_idle_minutes))
    db.commit()
    return session, user


def revoke_session(db: Session, session: AuthSession, reason: str) -> None:
    session.revoked_at = utcnow()
    session.revoked_reason = reason


def revoke_user_sessions(
    db: Session,
    user_id: int,
    *,
    except_session_id: int | None = None,
    reason: str = "revoked",
) -> int:
    stmt = select(AuthSession).where(
        AuthSession.user_id == user_id,
        AuthSession.revoked_at.is_(None),
    )
    if except_session_id is not None:
        stmt = stmt.where(AuthSession.id != except_session_id)
    sessions = list(db.scalars(stmt))
    now = utcnow()
    for session in sessions:
        session.revoked_at = now
        session.revoked_reason = reason
    return len(sessions)


def create_token(
    db: Session, user: User, purpose: str, expires_at: datetime
) -> str:
    raw_token = generate_token()
    db.add(
        AuthToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=hash_token(raw_token),
            expires_at=expires_at,
        )
    )
    db.flush()
    return raw_token


def find_valid_token(
    db: Session, raw_token: str, purpose: str
) -> tuple[AuthToken, User] | None:
    now = utcnow()
    stmt = (
        select(AuthToken, User)
        .join(User, AuthToken.user_id == User.id)
        .where(
            AuthToken.token_hash == hash_token(raw_token),
            AuthToken.purpose == purpose,
            AuthToken.consumed_at.is_(None),
        )
    )
    row = db.execute(stmt).first()
    if row is None:
        return None
    token, user = row
    expires = ensure_aware(token.expires_at)
    if expires is None or expires <= now:
        return None
    return token, user


def consume_token(db: Session, token: AuthToken) -> bool:
    """Consume a token atomically so concurrent requests cannot both use it."""
    now = utcnow()
    result = db.execute(
        update(AuthToken)
        .where(AuthToken.id == token.id, AuthToken.consumed_at.is_(None))
        .values(consumed_at=now)
    )
    if result.rowcount != 1:
        db.rollback()
        return False
    token.consumed_at = now
    return True


def verify_user_password(user: User, password: str) -> bool:
    from app.core.security import verify_password

    return verify_password(user.password_hash, password)


def constant_time_equals(left: str, right: str) -> bool:
    return secrets.compare_digest(left, right)