"""Authentication HTTP routes.

Public responses are deliberately generic for login, registration and
password-reset requests so the API does not disclose whether an account
exists.  The session cookie is an opaque 256-bit token; only its SHA-256 hash
is stored in the database.  CSRF is enforced for cookie-authenticated
mutations.
"""
from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    hash_password,
    hash_token,
    verify_password_or_dummy,
)
from app.db.models import AuthSession, AuthToken, User
from app.db.session import get_db
from app.schemas.auth import (
    EmailVerifyRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    PasswordChangeRequest,
    PasswordResetRequest,
    RegisterRequest,
    SessionResponse,
    UserResponse,
)
from app.services.auth import (
    consume_token,
    create_session,
    create_token,
    ensure_aware,
    find_session,
    find_valid_token,
    record_audit,
    revoke_session,
    revoke_user_sessions,
    utcnow,
    verify_user_password,
)
from app.services.email import (
    EmailDeliveryError,
    EmailSender,
    NullEmailSender,
    build_reset_email,
    build_verification_email,
    get_email_sender,
)
from app.services.rate_limit import (
    email_key,
    ip_key,
    rate_limiter,
)

router = APIRouter(tags=["auth"])
logger = logging.getLogger(__name__)


def _cookie_name() -> str:
    # __Host- requires Secure, Path=/ and no Domain; production is HTTPS.
    if settings.app_env == "production":
        return "__Host-formnexa_session"
    return "formnexa_session"


def _cookie_secure() -> bool:
    return settings.app_env in {"production", "staging"}


def _set_session_cookie(response: Response, raw_token: str, expires_at: datetime) -> None:
    expires = ensure_aware(expires_at) or utcnow()
    max_age = max(0, int((expires - utcnow()).total_seconds()))
    response.set_cookie(
        key=_cookie_name(),
        value=raw_token,
        max_age=max_age,
        expires=expires,
        httponly=True,
        secure=_cookie_secure(),
        samesite="lax",
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=_cookie_name(),
        httponly=True,
        secure=_cookie_secure(),
        samesite="lax",
        path="/",
    )


def _session_payload(session: AuthSession) -> dict:
    user = session.user
    assert user is not None
    return SessionResponse(
        authenticated=True,
        user=UserResponse(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            email_verified=user.email_verified_at is not None,
            is_active=user.is_active,
            created_at=ensure_aware(user.created_at) or utcnow(),
        ),
        csrf_token=session.csrf_token,
        session_id=session.id,
        created_at=ensure_aware(session.created_at) or utcnow(),
        last_seen_at=ensure_aware(session.last_seen_at) or utcnow(),
        expires_at=ensure_aware(session.expires_at) or utcnow(),
    ).model_dump(mode="json")


def _require_csrf(session: AuthSession, token: str | None) -> None:
    if not token or not secrets.compare_digest(session.csrf_token, token):
        raise HTTPException(status_code=403, detail="Invalid CSRF token")


def _rate_limit(keys: list[tuple[str, int, int]]) -> None:
    allowed, retry_after = rate_limiter.try_consume(keys)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )


def _ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _email_configured(sender: EmailSender) -> bool:
    return not isinstance(sender, NullEmailSender)


def _get_current_session(
    request: Request, db: Annotated[Session, Depends(get_db)]
) -> AuthSession:
    raw_token = request.cookies.get(_cookie_name())
    if not raw_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    found = find_session(db, raw_token)
    if found is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return found[0]


def _require_csrf_session(
    session: AuthSession = Depends(_get_current_session),
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> AuthSession:
    _require_csrf(session, x_csrf_token)
    return session


@router.get("/session", response_model=SessionResponse)
def get_session(request: Request, db: Annotated[Session, Depends(get_db)]) -> Response:
    raw_token = request.cookies.get(_cookie_name())
    if not raw_token:
        return JSONResponse(SessionResponse(authenticated=False).model_dump(mode="json"))

    found = find_session(db, raw_token)
    if found is None:
        response = JSONResponse(SessionResponse(authenticated=False).model_dump(mode="json"))
        _clear_session_cookie(response)
        return response

    session, _user = found
    return JSONResponse(_session_payload(session))


@router.post("/register", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    email_sender: EmailSender = Depends(get_email_sender),
) -> MessageResponse:
    _rate_limit(
        [
            (ip_key(_ip(request)), 10, 3600),
            (email_key(payload.email), 5, 3600),
        ]
    )

    if not _email_configured(email_sender):
        # Never create an account that cannot receive its verification link.
        logger.error(
            "Registration rejected: email delivery is not configured "
            "(EMAIL_MODE=%s)",
            settings.email_mode,
        )
        raise HTTPException(
            status_code=503,
            detail="Email delivery is temporarily unavailable. Registration was not completed.",
        )

    password_hash = hash_password(payload.password)
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        record_audit(
            db,
            "register_rejected_duplicate",
            request=request,
            details={"reason": "email_already_registered"},
        )
        db.commit()
        # Deliberately generic: the response does not disclose that the
        # address exists. Hashing above keeps the duplicate path comparable
        # in cost to a successful registration.
        return MessageResponse(
            message="If that e-mail can be registered, a verification message is on its way."
        )

    user = User(
        email=payload.email,
        password_hash=password_hash,
        display_name=payload.name,
        is_active=True,
        email_verified_at=None,
    )
    try:
        db.add(user)
        db.flush()
        now = utcnow()
        raw_token = create_token(
            db,
            user,
            "email_verification",
            now + timedelta(hours=settings.email_verification_ttl_hours),
        )
    except IntegrityError:
        # Lost a race with another concurrent registration.  Roll back and
        # return the same generic response; the account exists or the token
        # row was rejected, and no half-created state is left behind.
        db.rollback()
        return MessageResponse(
            message="If that e-mail can be registered, a verification message is on its way."
        )

    record_audit(db, "register_success", user_id=user.id, request=request)

    try:
        email_sender.send(build_verification_email(payload.email, raw_token))
    except EmailDeliveryError:
        # Do not leave a half-registered account behind when the provider is
        # unavailable.  The user can retry once e-mail works.
        db.rollback()
        logger.error("Registration e-mail failed for a new account; registration rolled back")
        raise HTTPException(
            status_code=503,
            detail="Email delivery is temporarily unavailable. Registration was not completed.",
        )

    db.commit()

    return MessageResponse(
        message="If that e-mail can be registered, a verification message is on its way."
    )


@router.post("/login", response_model=SessionResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    _rate_limit(
        [
            (ip_key(_ip(request)), 20, 900),
            (email_key(payload.email), 10, 900),
        ]
    )

    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None:
        # Equalise the unknown-account path with a real verification.
        verify_password_or_dummy(None, payload.password)
        record_audit(
            db,
            "login_failed",
            request=request,
            details={"reason": "unknown_email"},
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if not verify_user_password(user, payload.password):
        record_audit(
            db,
            "login_failed",
            user_id=user.id,
            request=request,
            details={"reason": "invalid_password"},
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if not user.is_active:
        record_audit(
            db,
            "login_failed",
            user_id=user.id,
            request=request,
            details={"reason": "inactive"},
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if user.email_verified_at is None:
        # The password was already verified, so this is not an account-
        # enumeration signal.  Return a distinct, non-identifying state so
        # the client can offer a resend action; no user object or e-mail is
        # included in the response.
        record_audit(
            db,
            "login_blocked_unverified",
            user_id=user.id,
            request=request,
            details={"reason": "email_not_verified"},
        )
        db.commit()
        raise HTTPException(
            status_code=403,
            detail="Email verification required. Check your e-mail or resend the verification link.",
            headers={"Cache-Control": "no-store"},
        )

    # Sessions are independent: a new login does not revoke other devices.
    session, raw_token = create_session(db, user, request)
    record_audit(db, "login_success", user_id=user.id, request=request)
    db.commit()

    response = JSONResponse(_session_payload(session))
    _set_session_cookie(response, raw_token, session.expires_at)
    return response


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    session: AuthSession = Depends(_require_csrf_session),
) -> Response:
    revoke_session(db, session, "logout")
    db.commit()
    response = Response(status_code=204)
    _clear_session_cookie(response)
    return response


@router.post("/password", response_model=SessionResponse)
@router.post("/password/change", response_model=SessionResponse)
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    session: AuthSession = Depends(_require_csrf_session),
) -> Response:
    _rate_limit([(ip_key(_ip(request)), 10, 900)])

    user = session.user
    assert user is not None
    if not verify_user_password(user, payload.current_password):
        record_audit(
            db,
            "password_change_failed",
            user_id=user.id,
            request=request,
            details={"reason": "invalid_current_password"},
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Current password is incorrect.")

    if verify_user_password(user, payload.new_password):
        raise HTTPException(
            status_code=400, detail="New password must be different from the current password."
        )

    user.password_hash = hash_password(payload.new_password)
    # A password change invalidates outstanding reset links for the account.
    reset_tokens = db.scalars(
        select(AuthToken).where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == "password_reset",
            AuthToken.consumed_at.is_(None),
        )
    ).all()
    for reset_token in reset_tokens:
        reset_token.consumed_at = utcnow()
    revoke_user_sessions(db, user.id, reason="password_changed")
    new_session, raw_token = create_session(db, user, request)
    record_audit(db, "password_changed", user_id=user.id, request=request)
    db.commit()

    response = JSONResponse(_session_payload(new_session))
    _set_session_cookie(response, raw_token, new_session.expires_at)
    return response


@router.post("/password/forgot", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    email_sender: EmailSender = Depends(get_email_sender),
) -> MessageResponse:
    _rate_limit(
        [
            (ip_key(_ip(request)), 20, 3600),
            (email_key(payload.email), 5, 3600),
        ]
    )

    if not _email_configured(email_sender):
        # Same response for every address when the feature is disabled, so
        # this is not an account oracle.
        raise HTTPException(
            status_code=503,
            detail="Email delivery is temporarily unavailable.",
        )

    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None:
        return MessageResponse(
            message="If an account exists for that e-mail, a reset message is on its way."
        )

    now = utcnow()
    raw_token = create_token(
        db,
        user,
        "password_reset",
        now + timedelta(minutes=settings.password_reset_ttl_minutes),
    )
    db.commit()

    try:
        email_sender.send(build_reset_email(payload.email, raw_token))
    except EmailDeliveryError:
        # Remove the now-unusable token; the account itself is untouched.
        token = db.scalar(
            select(AuthToken).where(AuthToken.token_hash == hash_token(raw_token))
        )
        if token is not None:
            db.delete(token)
            db.commit()
        raise HTTPException(
            status_code=503,
            detail="Email delivery is temporarily unavailable. Please try again later.",
        )

    record_audit(
        db,
        "password_reset_requested",
        user_id=user.id,
        request=request,
    )
    db.commit()
    return MessageResponse(
        message="If an account exists for that e-mail, a reset message is on its way."
    )


@router.post("/password/reset", response_model=MessageResponse)
def reset_password(
    payload: PasswordResetRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    _rate_limit([(ip_key(_ip(request)), 20, 900)])

    found = find_valid_token(db, payload.token, "password_reset")
    if found is None:
        raise HTTPException(
            status_code=400,
            detail="This reset link is invalid or has expired.",
        )
    token, user = found

    if verify_user_password(user, payload.new_password):
        raise HTTPException(
            status_code=400,
            detail="New password must be different from the current password.",
        )

    user.password_hash = hash_password(payload.new_password)
    if not consume_token(db, token):
        raise HTTPException(
            status_code=400,
            detail="This reset link is invalid or has expired.",
        )
    # A reset completion invalidates every other outstanding reset token
    # for the account, not just the link used.
    other_reset_tokens = db.scalars(
        select(AuthToken).where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == "password_reset",
            AuthToken.consumed_at.is_(None),
            AuthToken.id != token.id,
        )
    ).all()
    for other in other_reset_tokens:
        other.consumed_at = utcnow()
    revoke_user_sessions(db, user.id, reason="password_reset")
    record_audit(db, "password_reset_completed", user_id=user.id, request=request)
    db.commit()
    return MessageResponse(
        message="Your password has been updated. Sign in with your new password."
    )


@router.post("/email/resend", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def resend_verification(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    email_sender: EmailSender = Depends(get_email_sender),
) -> MessageResponse:
    _rate_limit(
        [
            (ip_key(_ip(request)), 20, 3600),
            (email_key(payload.email), 5, 900),
        ]
    )

    if not _email_configured(email_sender):
        logger.error(
            "Verification resend rejected: email delivery is not configured "
            "(EMAIL_MODE=%s)",
            settings.email_mode,
        )
        raise HTTPException(
            status_code=503,
            detail="Email delivery is temporarily unavailable.",
        )

    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or user.email_verified_at is not None:
        # The same response for unknown, verified and (after the work above)
        # unverified requests; never disclose account state.
        return MessageResponse(
            message="If that e-mail can be verified, a new message is on its way."
        )

    now = utcnow()
    # A new verification link supersedes any older unexpired link.  Old rows
    # are consumed rather than deleted so the history is auditable.
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == "email_verification",
            AuthToken.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )
    raw_token = create_token(
        db,
        user,
        "email_verification",
        now + timedelta(hours=settings.email_verification_ttl_hours),
    )
    try:
        email_sender.send(build_verification_email(payload.email, raw_token))
    except EmailDeliveryError:
        token = db.scalar(
            select(AuthToken).where(AuthToken.token_hash == hash_token(raw_token))
        )
        if token is not None:
            db.delete(token)
        db.rollback()
        logger.error("Verification e-mail failed during resend; token rolled back")
        raise HTTPException(
            status_code=503,
            detail="Email delivery is temporarily unavailable. Please try again later.",
        )

    record_audit(
        db,
        "email_verification_resent",
        user_id=user.id,
        request=request,
    )
    db.commit()
    return MessageResponse(
        message="If that e-mail can be verified, a new message is on its way."
    )


@router.post("/email/verify", response_model=MessageResponse)
def verify_email(
    payload: EmailVerifyRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    _rate_limit([(ip_key(_ip(request)), 30, 900)])

    found = find_valid_token(db, payload.token, "email_verification")
    if found is None:
        raise HTTPException(
            status_code=400,
            detail="This verification link is invalid or has expired.",
        )
    token, user = found

    if user.email_verified_at is None:
        user.email_verified_at = utcnow()
    if not consume_token(db, token):
        raise HTTPException(
            status_code=400,
            detail="This verification link is invalid or has expired.",
        )
    record_audit(db, "email_verified", user_id=user.id, request=request)
    db.commit()
    return MessageResponse(message="Your e-mail address has been verified.")


