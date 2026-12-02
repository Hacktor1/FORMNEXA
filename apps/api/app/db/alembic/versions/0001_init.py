"""Version 0001 — initial schema (PHASE 0).

Creates the seven FORMNEXA entities from the spec:
    authors, categories, licenses, models, model_files,
    collections, collection_models.

Foreign keys are declared inline at `create_table` time because the
SQLite dialect (PHASE 0 local dev) cannot add constraints after
creation. The PostgreSQL target (Docker, PHASE 3+) can use the same
tables via Alembic upgrade head on a server.

Zero soft-deletes; simple FK with realistic ondelete behaviour.
"""
from datetime import datetime
from typing import Sequence

from alembic import op
from sqlalchemy import text
import sqlalchemy as sa

# Revision identifiers
revision: str = "0001_init"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # ── authors ──────────────────────────────────────────────
    op.create_table(
        "authors",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("profile_image", sa.String(length=512), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_authors_display_name", "authors", ["display_name"])
    op.create_index("ix_authors_id", "authors", ["id"])

    # ── categories ───────────────────────────────────────────
    op.create_table(
        "categories",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("parent_id", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            ["categories.id"],
            ondelete="SET NULL",
        ),
    )
    op.create_index("ix_categories_id", "categories", ["id"])
    op.create_index("ix_categories_name", "categories", ["name"])
    op.create_index("ix_categories_slug", "categories", ["slug"])

    # ── licenses ─────────────────────────────────────────────
    op.create_table(
        "licenses",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("commercial_use", sa.Boolean(), nullable=False),
        sa.Column("modification_allowed", sa.Boolean(), nullable=False),
        sa.Column("attribution_required", sa.Boolean(), nullable=False),
        sa.Column("source_url", sa.String(length=512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_licenses_id", "licenses", ["id"])

    # ── models ───────────────────────────────────────────────
    op.create_table(
        "models",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("slug", sa.String(length=220), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category_id", sa.BigInteger(), nullable=True),
        sa.Column("author_id", sa.BigInteger(), nullable=True),
        sa.Column("license_id", sa.BigInteger(), nullable=True),
        sa.Column("thumbnail", sa.String(length=512), nullable=True),
        sa.Column("preview_file", sa.String(length=512), nullable=True),
        sa.Column("visibility", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["author_id"], ["authors.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["license_id"], ["licenses.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_models_id", "models", ["id"])
    op.create_index("ix_models_slug", "models", ["slug"], unique=True)
    op.create_index("ix_models_title", "models", ["title"])
    op.create_index("ix_models_visibility", "models", ["visibility"])

    # ── model_files ──────────────────────────────────────────
    op.create_table(
        "model_files",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("model_id", sa.BigInteger(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("format", sa.String(length=20), nullable=False),
        sa.Column("size", sa.BigInteger(), nullable=False),
        sa.Column("storage_path", sa.String(length=512), nullable=True),
        sa.Column("checksum", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["model_id"], ["models.id"], ondelete="CASCADE"
        ),
    )
    op.create_index("ix_model_files_id", "model_files", ["id"])
    op.create_index("ix_model_files_model_id", "model_files", ["model_id"])
    op.create_index(
        "ix_model_files_checksum", "model_files", ["checksum"]
    )
    op.create_index("ix_model_files_format", "model_files", ["format"])

    # ── collections ──────────────────────────────────────────
    op.create_table(
        "collections",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("thumbnail", sa.String(length=512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_collections_id", "collections", ["id"])
    op.create_index("ix_collections_title", "collections", ["title"])

    # ── collection_models (many-to-many) ─────────────────────
    op.create_table(
        "collection_models",
        sa.Column("collection_id", sa.BigInteger(), nullable=False),
        sa.Column("model_id", sa.BigInteger(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("collection_id", "model_id"),
        sa.ForeignKeyConstraint(
            ["collection_id"], ["collections.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["model_id"], ["models.id"], ondelete="CASCADE"
        ),
    )
    op.create_index(
        "ix_collection_models_collection_id",
        "collection_models",
        ["collection_id"],
    )
    op.create_index(
        "ix_collection_models_model_id",
        "collection_models",
        ["model_id"],
    )

    # ── DEFAULT SEED DATA ────────────────────────────────────
    # A small set of categories so the Explore/Homepage has data.
    seed_categories = [
        ("Electronics", "electronics", None),
        ("Mechanical Engineering", "mechanical-engineering", None),
        ("Workshop", "workshop", None),
        ("Home & Living", "home-living", None),
        ("Robotics", "robotics", None),
        ("Tools", "tools", None),
    ]
    bind = op.get_bind()
    # Deterministic seed ids; idempotent on re-run (SQLite unique slug).
    _seed_cats = {
        "electronics": 1,
        "mechanical-engineering": 2,
        "workshop": 3,
        "home-living": 4,
        "robotics": 5,
        "tools": 6,
    }
    for slug, cat_id in _seed_cats.items():
        exists = bind.execute(
            sa.text("SELECT 1 FROM categories WHERE slug = :slug LIMIT 1"),
            {"slug": slug},
        ).fetchone()
        if not exists:
            bind.execute(
                sa.text(
                    "INSERT INTO categories "
                    "(id, name, slug, parent_id, created_at, updated_at) "
                    "VALUES (:id, :name, :slug, :parent_id, :created_at, :updated_at)"
                ),
                {
                    "id": cat_id,
                    "name": slug.replace("-", " ").title(),
                    "slug": slug,
                    "parent_id": None,
                    "created_at": "datetime('now')",
                    "updated_at": "datetime('now')",
                },
            )

    # Default licenses (per the spec's fields).
    seed_licenses = [
        (
            "CC BY 4.0",
            False,
            True,
            True,
            "https://creativecommons.org/licenses/by/4.0/",
        ),
        (
            "CC BY-SA 4.0",
            False,
            True,
            True,
            "https://creativecommons.org/licenses/by-sa/4.0/",
        ),
        (
            "CC BY-NC 4.0",
            False,
            True,
            True,
            "https://creativecommons.org/licenses/by-nc/4.0/",
        ),
        (
            "CC0 1.0",
            True,
            True,
            False,
            "https://creativecommons.org/publicdomain/zero/1.0/",
        ),
        (
            "Custom",
            True,
            True,
            False,
            None,
        ),
    ]
    for idx, (name, commercial_use, modification_allowed, attribution, src) in enumerate(
        seed_licenses, start=1
    ):
        exists = bind.execute(
            sa.text("SELECT 1 FROM licenses WHERE name = :name LIMIT 1"),
            {"name": name},
        ).fetchone()
        if not exists:
            bind.execute(
                sa.text(
                    "INSERT INTO licenses "
                    "(id, name, commercial_use, modification_allowed, "
                    "attribution_required, source_url, created_at, updated_at) "
                    "VALUES (:id, :name, :commercial_use, :modification_allowed, "
                    ":attribution_required, :source_url, :created_at, :updated_at)"
                ),
                {
                    "id": idx,
                    "name": name,
                    "commercial_use": commercial_use,
                    "modification_allowed": modification_allowed,
                    "attribution_required": attribution,
                    "source_url": src,
                    "created_at": "datetime('now')",
                    "updated_at": "datetime('now')",
                },
            )

    # Seed authors.
    seed_authors = [
        ("Formnex Labs", None),
        ("Community Contributor", None),
        ("Open Makers", None),
        ("Professional Studio", None),
    ]
    for idx, (display_name, _) in enumerate(seed_authors, start=1):
        exists = bind.execute(
            sa.text(
                "SELECT 1 FROM authors WHERE display_name = :name LIMIT 1"
            ),
            {"name": display_name},
        ).fetchone()
        if not exists:
            bind.execute(
                sa.text(
                    "INSERT INTO authors "
                    "(id, display_name, profile_image, description, "
                    "created_at, updated_at) "
                    "VALUES (:id, :display_name, NULL, NULL, "
                    "datetime('now'), datetime('now'))"
                ),
                {
                    "id": idx,
                    "display_name": display_name,
                },
            )

    # Seed a handful of models tied to the seed data so the API
    # demonstrates a working entity graph out of the box.
    seed_models = [
        (
            "starter-robot-arm",
            "Starter Robot Arm Kit",
            "A small 3-axis robotic arm for education and prototyping. "
            "Includes base, 3 servo motors, and a simple Python/Arduino SDK.",
            "electronics",
            "Formnex Labs",
            "Custom",
        ),
        (
            "desktop-calculator",
            "Desk Calculator",
            "A precision desktop calculator with a large LCD display and "
            "mechanical keypad. Great for the workshop.",
            "workshop",
            "Open Makers",
            "CC0 1.0",
        ),
        (
            "smart-lock",
            "Smart Door Lock",
            "A low-power smart lock with BLE connectivity and a simple "
            "key-card reader. Indoor / outdoor rated.",
            "electronics",
            "Proprietary",
            "Custom",
        ),
        (
            "modular-rack",
            "Modular Electronics Rack",
            "A 19-inch shallow rack with cable-management channels. "
            "Interchangeable rails for sensors and controllers.",
            "robotics",
            "Formnex Labs",
            "CC BY 4.0",
        ),
    ]
    for idx, (slug, title, desc, cat_slug, author_name, lic_name) in enumerate(
        seed_models, start=1
    ):
        cat_id = bind.execute(
            sa.text("SELECT id FROM categories WHERE slug = :slug"),
            {"slug": cat_slug},
        ).scalar()
        auth_id = bind.execute(
            sa.text("SELECT id FROM authors WHERE display_name = :name"),
            {"name": author_name},
        ).scalar()
        lic_id = bind.execute(
            sa.text("SELECT id FROM licenses WHERE name = :name"),
            {"name": lic_name},
        ).scalar()
        if cat_id and auth_id and lic_id:
            bind.execute(
                sa.text(
                    "INSERT INTO models "
                    "(id, slug, title, description, category_id, author_id, license_id, "
                    "thumbnail, preview_file, visibility, created_at, updated_at) "
                    "VALUES (:id, :slug, :title, :desc, :cat_id, :auth_id, :lic_id, "
                    ":thumb, :preview, 'public', "
                    "datetime('now'), datetime('now'))"
                ),
                {
                    "id": idx,
                    "slug": slug,
                    "title": title,
                    "desc": desc,
                    "cat_id": cat_id,
                    "auth_id": auth_id,
                    "lic_id": lic_id,
                    "thumb": f"https://cdn.formnexa.dev/thumbs/{slug}.jpg",
                    "preview": f"previews/{slug}.jpg",
                },
            )


def downgrade() -> None:
    # Drop in reverse order of creation to respect FK constraints.
    op.drop_table("collection_models")
    op.drop_table("collections")
    op.drop_table("model_files")
    op.drop_table("models")
    op.drop_table("licenses")
    op.drop_table("categories")
    op.drop_table("authors")
