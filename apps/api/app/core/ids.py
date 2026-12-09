"""Portable integer sequence for the application's bigint primary keys.

SQLite and PostgreSQL both support ``UPDATE ... RETURNING``.  A single sequence
table keeps new Author/Project rows insertable without changing the existing
legacy author ids or adding dialect-specific serial columns.
"""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session

_SEQUENCE_TABLE = "id_sequences"


def next_id(db: Session, name: str) -> int:
    """Return the next value for a named sequence, advancing it atomically."""
    row = db.execute(
        text(f"UPDATE {_SEQUENCE_TABLE} SET value = value + 1 WHERE name = :name RETURNING value"),
        {"name": name},
    ).first()
    if row is None:
        raise RuntimeError(f"Missing id sequence: {name}")
    return int(row[0])