"""Google Identity Services, bound to a single browser and existing sessions policy."""
from datetime import timedelta
from secrets import compare_digest, token_urlsafe

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from pydantic import BaseModel, EmailStr, SecretStr, TypeAdapter
from requests.exceptions import RequestException
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.auth import (_cookie_secure, _ip, _rate_limit, _session_payload,
                          _set_session_cookie)
from app.core.config import settings
from app.core.security import hash_password, hash_token
from app.db.models import GoogleChallenge, User
from app.db.session import get_db
from app.services.auth import create_session, record_audit, utcnow

router = APIRouter(tags=["auth"])


class Credential(BaseModel):
    credential: SecretStr


def _cookie():
    return "__Host-fnx_google" if _cookie_secure() else "fnx_google"


def _check_origin(request: Request):
    origin = request.headers.get("origin", "")
    if origin not in {settings.app_public_url.rstrip("/"), *settings.cors_origins_list}:
        raise HTTPException(403, "Invalid browser origin")
    if not origin.startswith("https://") and origin.split(":")[:2] != ["http", "//localhost"]:
        raise HTTPException(403, "Google sign-in requires HTTPS or localhost")


def _verify(value: str):
    transport = GoogleRequest()
    try:
        return id_token.verify_oauth2_token(
            value, lambda *args, **kwargs: transport(*args, **kwargs, timeout=6),
            audience=settings.google_client_id,
        )
    finally:
        transport.session.close()


@router.post("/google/challenge")
def challenge(request: Request, db: Session = Depends(get_db)):
    if not settings.google_client_id:
        return {"enabled": False}
    _check_origin(request)
    _rate_limit([("google-start:" + _ip(request), 40, 900)])
    raw = token_urlsafe(32)
    now = utcnow()
    db.execute(delete(GoogleChallenge).where(GoogleChallenge.expires_at <= now))
    nonce = hash_token(raw)
    db.add(GoogleChallenge(nonce=nonce, expires_at=now + timedelta(minutes=5)))
    db.commit()
    response = JSONResponse({"enabled": True, "client_id": settings.google_client_id, "nonce": nonce})
    response.set_cookie(_cookie(), raw, max_age=300, path="/", httponly=True,
                        secure=_cookie_secure(), samesite="strict")
    return response


@router.post("/google")
def google_login(payload: Credential, request: Request, db: Session = Depends(get_db)):
    if not settings.google_client_id:
        raise HTTPException(404, "Sign-in provider unavailable")
    _check_origin(request)
    _rate_limit([("google-login:" + _ip(request), 20, 900)])
    invalid = HTTPException(401, "Google sign-in failed")
    raw = request.cookies.get(_cookie())
    value = payload.credential.get_secret_value()
    if not raw or not 1 <= len(value) <= 16384:
        raise invalid
    nonce = hash_token(raw)
    claimed = db.execute(delete(GoogleChallenge).where(
        GoogleChallenge.nonce == nonce, GoogleChallenge.expires_at > utcnow()
    ).returning(GoogleChallenge.nonce)).scalar_one_or_none()
    db.commit()
    if not claimed:
        raise invalid
    try:
        claims = _verify(value)
        sub = claims["sub"]
        email = str(TypeAdapter(EmailStr).validate_python(claims["email"])).lower()
        if (not isinstance(sub, str) or not 1 <= len(sub) <= 255
                or claims.get("email_verified") is not True
                or claims.get("aud") != settings.google_client_id
                or claims.get("iss") not in ("accounts.google.com", "https://accounts.google.com")
                or not compare_digest(claims.get("nonce", ""), nonce)
                or not (email.endswith("@gmail.com") or claims.get("hd"))):
            raise invalid
    except (KeyError, TypeError, ValueError, GoogleAuthError, RequestException):
        raise invalid from None

    user = db.scalar(select(User).where(User.google_sub == sub))
    if user is None:
        if db.scalar(select(User.id).where(User.email == email)) is not None:
            raise HTTPException(409, "Use the existing sign-in method")
        user = User(google_sub=sub, email=email, email_verified_at=utcnow(),
                    password_hash=hash_password(token_urlsafe(48)),
                    display_name=(str(claims.get("name") or "").strip() or "Maker")[:120])
        db.add(user)
    elif not user.is_active or user.email != email:
        raise invalid
    try:
        db.flush()
        session, token = create_session(db, user, request)
        record_audit(db, "login_success", user_id=user.id, request=request)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise invalid from None
    response = JSONResponse(_session_payload(session))
    response.delete_cookie(_cookie(), path="/", secure=_cookie_secure(), httponly=True, samesite="strict")
    _set_session_cookie(response, token, session.expires_at)
    return response
