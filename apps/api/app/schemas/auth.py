"""Request/response schemas for account authentication."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, field_validator


def _password_policy(value: str) -> str:
    if len(value.encode("utf-8")) > 1024:
        raise ValueError("Password must be at most 1024 bytes")
    return value


class RegisterRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=12, max_length=1024)] = Field(
        ...,
        description="At least 12 characters and at most 1024 bytes.",
    )
    name: Annotated[str, Field(min_length=1, max_length=120)] = Field(...)

    @field_validator("email")
    @classmethod
    def _normalise_email(cls, value: EmailStr) -> str:
        email = str(value).strip().lower()
        if len(email) > 320:
            raise ValueError("Email is too long")
        return email

    @field_validator("password")
    @classmethod
    def _check_password_bytes(cls, value: str) -> str:
        return _password_policy(value)

    @field_validator("name")
    @classmethod
    def _normalise_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Name must not be empty")
        return cleaned


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=1024)]

    @field_validator("email")
    @classmethod
    def _normalise_email(cls, value: EmailStr) -> str:
        email = str(value).strip().lower()
        if len(email) > 320:
            raise ValueError("Email is too long")
        return email

    @field_validator("password")
    @classmethod
    def _check_password_bytes(cls, value: str) -> str:
        return _password_policy(value)


class PasswordResetRequest(BaseModel):
    token: Annotated[str, Field(min_length=20, max_length=256)]
    new_password: Annotated[str, Field(min_length=12, max_length=1024)]

    @field_validator("token")
    @classmethod
    def _strip_token(cls, value: str) -> str:
        return value.strip()

    @field_validator("new_password")
    @classmethod
    def _check_password_bytes(cls, value: str) -> str:
        return _password_policy(value)


class PasswordChangeRequest(BaseModel):
    current_password: Annotated[str, Field(min_length=1, max_length=1024)]
    new_password: Annotated[str, Field(min_length=12, max_length=1024)]

    @field_validator("current_password")
    @classmethod
    def _check_current_password_bytes(cls, value: str) -> str:
        return _password_policy(value)

    @field_validator("new_password")
    @classmethod
    def _check_new_password_bytes(cls, value: str) -> str:
        return _password_policy(value)


class EmailVerifyRequest(BaseModel):
    token: Annotated[str, Field(min_length=20, max_length=256)]

    @field_validator("token")
    @classmethod
    def _strip_token(cls, value: str) -> str:
        return value.strip()


class ForgotPasswordRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _normalise_email(cls, value: EmailStr) -> str:
        email = str(value).strip().lower()
        if len(email) > 320:
            raise ValueError("Email is too long")
        return email


class UserResponse(BaseModel):
    id: int
    email: str
    display_name: str
    email_verified: bool
    is_active: bool
    created_at: datetime


class SessionResponse(BaseModel):
    authenticated: bool
    user: UserResponse | None = None
    csrf_token: str | None = None
    session_id: int | None = None
    created_at: datetime | None = None
    last_seen_at: datetime | None = None
    expires_at: datetime | None = None


class MessageResponse(BaseModel):
    message: str