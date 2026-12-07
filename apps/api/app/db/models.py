"""SQLAlchemy ORM models — FORMNEXA PHASE 0 (DB entities from the spec).

Entities implemented (PHASE 0):
    Model, ModelFile, Category, Author, License, Collection,
    CollectionModel.

All public attributes are plain data (no secrets, no internal paths).
"""
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.session import Base  # noqa: F401  (registers the Base)


class Author(Base):
    __tablename__ = "authors"

    id = Column(BigInteger, primary_key=True)
    display_name = Column(String(120), nullable=False, index=True)
    profile_image = Column(String(512))  # public-facing URL only
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    models = relationship("Model", back_populates="author", foreign_keys="Model.author_id")


class Category(Base):
    __tablename__ = "categories"

    id = Column(BigInteger, primary_key=True)
    name = Column(String(120), nullable=False, index=True)
    slug = Column(String(120), nullable=False, unique=True, index=True)
    parent_id = Column(
        BigInteger, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    parent = relationship("Category", remote_side=[id], backref="children")
    models = relationship("Model", back_populates="category", foreign_keys="Model.category_id")


class License(Base):
    __tablename__ = "licenses"

    id = Column(BigInteger, primary_key=True)
    name = Column(String(120), nullable=False)
    commercial_use = Column(Boolean, nullable=False, default=False)
    modification_allowed = Column(Boolean, nullable=False, default=False)
    attribution_required = Column(Boolean, nullable=False, default=True)
    source_url = Column(String(512))
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    models = relationship("Model", back_populates="license", foreign_keys="Model.license_id")


class Model(Base):
    __tablename__ = "models"

    id = Column(BigInteger, primary_key=True)
    slug = Column(String(220), nullable=False, unique=True, index=True)
    title = Column(String(220), nullable=False)
    description = Column(Text)
    category_id = Column(BigInteger, ForeignKey("categories.id"), nullable=True, index=True)
    author_id = Column(BigInteger, ForeignKey("authors.id"), nullable=True, index=True)
    license_id = Column(BigInteger, ForeignKey("licenses.id"), nullable=True, index=True)
    # public-facing references only (PHASE 3+ holds the actual files)
    thumbnail = Column(String(512))
    preview_file = Column(String(512))  # e.g. "previews/abc123.jpg"
    visibility = Column(String(20), nullable=False, default="public")
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    category = relationship("Category", back_populates="models")
    author = relationship("Author", back_populates="models")
    license = relationship("License", back_populates="models")
    model_files = relationship(
        "ModelFile", back_populates="model", cascade="all, delete-orphan"
    )
    collection_models = relationship(
        "CollectionModel", back_populates="model", cascade="all, delete-orphan"
    )


class ModelFile(Base):
    __tablename__ = "model_files"

    id = Column(BigInteger, primary_key=True)
    model_id = Column(
        BigInteger, ForeignKey("models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    filename = Column(String(255), nullable=False)  # public filename only
    format = Column(String(20), nullable=False)  # glb | gltf | stl | 3mf | obj | step
    size = Column(BigInteger, nullable=False)
    # storage_path is intentionally NOT exposed via the API
    storage_path = Column(String(512))
    checksum = Column(String(128), nullable=False)  # sha-256 hash
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    model = relationship("Model", back_populates="model_files")


class Collection(Base):
    __tablename__ = "collections"

    id = Column(BigInteger, primary_key=True)
    title = Column(String(220), nullable=False)
    description = Column(Text)
    thumbnail = Column(String(512))
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    models = relationship(
        "CollectionModel", back_populates="collection", cascade="all, delete-orphan"
    )


class CollectionModel(Base):
    __tablename__ = "collection_models"

    collection_id = Column(
        BigInteger,
        ForeignKey("collections.id", ondelete="CASCADE"),
        primary_key=True,
    )
    model_id = Column(
        BigInteger, ForeignKey("models.id", ondelete="CASCADE"), primary_key=True
    )
    position = Column(Integer, nullable=False, default=0)

    collection = relationship("Collection", back_populates="models")
    model = relationship("Model", back_populates="collection_models")
