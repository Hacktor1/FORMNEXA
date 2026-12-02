"""Database layer (PHASE 0): sync engine, session, get_db factory.

Docker Postgres (postgresql+psycopg://) is the shipped default;
a local SQLite file is a fallback for developers without Docker
(backed by aiosqlite). Set DATABASE_URL in .env to switch.
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

from app.core.config import settings

# postgresql+psycopg://... / sqlite+aiosqlite://...
_DATABASE_URL: str = settings.database_url

engine = create_engine(
    _DATABASE_URL,
    pool_pre_ping=True,
    future=True,
)

TestingSessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Generator:
    """Yield a DB session; closes automatically on exit."""
    with TestingSessionLocal() as session:
        yield session
