"""Slug helpers for public creator and project identities.

Slugs are stable, URL-safe and limited to ASCII letters, digits and single
hyphens.  Czech and other accented characters are transliterated so a display
name such as "Česká makerska" becomes a usable public slug.
"""
from __future__ import annotations

import re
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

# Common Latin letters that NFKD does not always decompose.  Keep the table
# small and explicit; unknown characters are dropped by the ASCII filter.
_TRANSLATION = str.maketrans(
    {
        "ł": "l",
        "Ł": "l",
        "đ": "d",
        "Đ": "D",
        "æ": "ae",
        "Æ": "AE",
        "œ": "oe",
        "Œ": "OE",
        "ø": "o",
        "Ø": "O",
        "þ": "th",
        "Þ": "Th",
        "ð": "d",
        "Ð": "D",
    }
)

_SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def slugify(value: str, max_length: int = 120) -> str:
    """Return a conservative slug for *value*.

    The result is never empty; callers that require a minimum length should
    validate the returned value (or use :func:`unique_slug` with a fallback).
    """
    normalized = unicodedata.normalize("NFKD", value).translate(_TRANSLATION)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    if not slug:
        return "item"
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip("-")
    return slug or "item"


def is_valid_slug(value: str, min_length: int = 3, max_length: int = 120) -> bool:
    return (
        min_length <= len(value) <= max_length
        and bool(_SLUG_PATTERN.fullmatch(value))
    )


def unique_slug(
    db: Session,
    base: str,
    model,
    *,
    column: str = "slug",
    fallback: str = "item",
    max_length: int = 120,
) -> str:
    """Return *base* as a unique slug for *model*, appending -2, -3, ... on clash.

    The check is advisory; callers must still handle ``IntegrityError`` from a
    concurrent insert.  ``column`` exists so creators and projects can share
    the helper without a generic mapper.
    """
    root = slugify(base, max_length=max_length)
    if root == "item" and fallback != "item":
        root = slugify(fallback, max_length=max_length)
    candidate = root[:max_length].rstrip("-") or "item"
    identifier = getattr(model, column)
    primary_key = getattr(model, "id")
    suffix = 2
    while db.scalar(select(primary_key).where(identifier == candidate)) is not None:
        suffix_text = f"-{suffix}"
        candidate = f"{root[: max_length - len(suffix_text)]}{suffix_text}"
        suffix += 1
    return candidate