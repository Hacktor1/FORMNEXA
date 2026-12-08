"""Password hashing and small authentication helpers.

Passwords are hashed with Argon2id.  Only hashes ever leave this module;
the authentication service never logs or serialises them.
"""
from __future__ import annotations

import hashlib
import secrets
import threading
from urllib.parse import urlparse

from argon2 import PasswordHasher
from argon2.exceptions import (
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)

# OWASP-recommended starting parameters for Argon2id.  If hardware changes,
# tune here and allow old hashes to be re-hashed on next successful login.
_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65_536,  # 64 MiB
    parallelism=4,
    hash_len=32,
    salt_len=16,
)

_dummy_hash: str | None = None
_dummy_lock = threading.Lock()


def hash_password(password: str) -> str:
    """Return an Argon2id hash for ``password``."""
    return _password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Return True when ``password`` matches ``password_hash``."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, ValueError):
        return False


def verify_password_or_dummy(password_hash: str | None, password: str) -> bool:
    """Verify against a dummy hash when no hash exists.

    Keeps the unknown-account login path roughly as expensive as a real
    verification.  It is a mitigation, not a constant-time guarantee.
    """
    global _dummy_hash
    if password_hash is None:
        with _dummy_lock:
            if _dummy_hash is None:
                _dummy_hash = hash_password(secrets.token_urlsafe(32))
            target = _dummy_hash
        password_hash = target
    return verify_password(password_hash, password)


def generate_token() -> str:
    """Return a 256-bit URL-safe opaque token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Hash an opaque bearer/session token for storage and lookups."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def mask_email(email: str) -> str:
    """Return a log-safe representation of an e-mail address."""
    local, _, domain = email.partition("@")
    if not domain:
        return "***"
    if len(local) <= 1:
        masked_local = "*"
    else:
        masked_local = local[0] + "*" * min(4, len(local) - 1)
    return f"{masked_local}@{domain}"


def is_relative_reference(path: str) -> bool:
    """True for a same-origin path (used for the post-login redirect)."""
    if not path or not path.startswith("/") or path.startswith("//"):
        return False
    if "\\" in path:
        return False
    parsed = urlparse(path)
    return not parsed.scheme and not parsed.netloc