"""Version 0001 — initial schema and seed data (PHASE 0).

Creates the seven FORMNEXA entities:
    authors, categories, licenses, models, model_files,
    collections, collection_models

The migration is portable across SQLite (local dev) and PostgreSQL
(Docker).  All timestamps are supplied as ISO-8601 strings from Python
instead of SQL functions, because the two dialects disagree on
``datetime('now')`` / ``now()``.

Seed data is idempotent where practical (looked up by natural key), so
the migration is safe to inspect/re-run on a scratch database.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa

# Revision identifiers
revision: str = "0001_init"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def _now() -> str:
    """UTC timestamp as an ISO-8601 string accepted by both dialects."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _scalar(bind, sql: str, params: dict):
    return bind.execute(sa.text(sql), params).scalar()


def upgrade() -> None:
    now = _now()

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
    op.create_index("ix_categories_name", "categories", ["name"])
    op.create_index("ix_categories_slug", "categories", ["slug"], unique=True)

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
    op.create_index("ix_models_slug", "models", ["slug"], unique=True)
    op.create_index("ix_models_title", "models", ["title"])
    op.create_index("ix_models_visibility", "models", ["visibility"])
    op.create_index("ix_models_category_id", "models", ["category_id"])
    op.create_index("ix_models_author_id", "models", ["author_id"])
    op.create_index("ix_models_license_id", "models", ["license_id"])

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
        sa.ForeignKeyConstraint(["model_id"], ["models.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_model_files_model_id", "model_files", ["model_id"])
    op.create_index("ix_model_files_checksum", "model_files", ["checksum"])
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
        sa.ForeignKeyConstraint(["model_id"], ["models.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_collection_models_collection_id", "collection_models", ["collection_id"]
    )
    op.create_index("ix_collection_models_model_id", "collection_models", ["model_id"])

    bind = op.get_bind()

    # ── seed: categories (id is deterministic for a clean database) ──
    seed_categories = [
        (1, "Electronics", "electronics"),
        (2, "Mechanical Engineering", "mechanical-engineering"),
        (3, "Workshop", "workshop"),
        (4, "Home & Living", "home-living"),
        (5, "Robotics", "robotics"),
        (6, "Tools", "tools"),
    ]
    for cat_id, name, slug in seed_categories:
        if _scalar(bind, "SELECT 1 FROM categories WHERE slug = :slug", {"slug": slug}):
            continue
        bind.execute(
            sa.text(
                "INSERT INTO categories "
                "(id, name, slug, parent_id, created_at, updated_at) "
                "VALUES (:id, :name, :slug, NULL, :now, :now)"
            ),
            {"id": cat_id, "name": name, "slug": slug, "now": now},
        )

    # ── seed: licenses ───────────────────────────────────────
    seed_licenses = [
        (1, "CC BY 4.0", False, True, True, "https://creativecommons.org/licenses/by/4.0/"),
        (2, "CC BY-SA 4.0", False, True, True, "https://creativecommons.org/licenses/by-sa/4.0/"),
        (3, "CC BY-NC 4.0", False, True, True, "https://creativecommons.org/licenses/by-nc/4.0/"),
        (4, "CC0 1.0", True, True, False, "https://creativecommons.org/publicdomain/zero/1.0/"),
        (5, "Custom", True, True, False, None),
    ]
    for lic_id, name, commercial, modification, attribution, source_url in seed_licenses:
        if _scalar(bind, "SELECT 1 FROM licenses WHERE name = :name", {"name": name}):
            continue
        bind.execute(
            sa.text(
                "INSERT INTO licenses "
                "(id, name, commercial_use, modification_allowed, "
                "attribution_required, source_url, created_at, updated_at) "
                "VALUES (:id, :name, :commercial, :modification, "
                ":attribution, :source_url, :now, :now)"
            ),
            {
                "id": lic_id,
                "name": name,
                "commercial": commercial,
                "modification": modification,
                "attribution": attribution,
                "source_url": source_url,
                "now": now,
            },
        )

    # ── seed: authors ────────────────────────────────────────
    # "Proprietary" was referenced by the smart-lock seed but missing;
    # without it that model silently failed to insert.
    seed_authors = [
        (1, "Formnex Labs"),
        (2, "Community Contributor"),
        (3, "Open Makers"),
        (4, "Professional Studio"),
        (5, "Proprietary"),
    ]
    for author_id, display_name in seed_authors:
        exists = _scalar(
            bind,
            "SELECT 1 FROM authors WHERE display_name = :name",
            {"name": display_name},
        )
        if exists:
            continue
        bind.execute(
            sa.text(
                "INSERT INTO authors "
                "(id, display_name, profile_image, description, created_at, updated_at) "
                "VALUES (:id, :name, NULL, NULL, :now, :now)"
            ),
            {"id": author_id, "name": display_name, "now": now},
        )

    # ── seed: models ─────────────────────────────────────────
    seed_models = [
        (
            1,
            "starter-robot-arm",
            "Starter Robot Arm Kit",
            "A small 3-axis robotic arm for education and prototyping. "
            "Includes base, 3 servo motors, and a simple Python/Arduino SDK.",
            "electronics",
            "Formnex Labs",
            "Custom",
        ),
        (
            2,
            "desktop-calculator",
            "Desk Calculator",
            "A precision desktop calculator with a large LCD display and "
            "mechanical keypad. Great for the workshop.",
            "workshop",
            "Open Makers",
            "CC0 1.0",
        ),
        (
            3,
            "smart-lock",
            "Smart Door Lock",
            "A low-power smart lock with BLE connectivity and a simple "
            "key-card reader. Indoor / outdoor rated.",
            "electronics",
            "Proprietary",
            "Custom",
        ),
        (
            4,
            "modular-rack",
            "Modular Electronics Rack",
            "A 19-inch shallow rack with cable-management channels. "
            "Interchangeable rails for sensors and controllers.",
            "robotics",
            "Formnex Labs",
            "CC BY 4.0",
        ),
    ]
    for (
        model_id,
        slug,
        title,
        description,
        category_slug,
        author_name,
        license_name,
    ) in seed_models:
        if _scalar(bind, "SELECT 1 FROM models WHERE slug = :slug", {"slug": slug}):
            continue
        category_id = _scalar(
            bind,
            "SELECT id FROM categories WHERE slug = :slug",
            {"slug": category_slug},
        )
        author_id = _scalar(
            bind,
            "SELECT id FROM authors WHERE display_name = :name",
            {"name": author_name},
        )
        license_id = _scalar(
            bind,
            "SELECT id FROM licenses WHERE name = :name",
            {"name": license_name},
        )
        if not (category_id and author_id and license_id):
            # Fail loudly instead of silently skipping a seed model.
            raise RuntimeError(
                f"Seed model {slug!r} has unresolved references "
                f"(category={category_id}, author={author_id}, license={license_id})"
            )
        bind.execute(
            sa.text(
                "INSERT INTO models "
                "(id, slug, title, description, category_id, author_id, license_id, "
                "thumbnail, preview_file, visibility, created_at, updated_at) "
                "VALUES (:id, :slug, :title, :desc, :cat_id, :auth_id, :lic_id, "
                ":thumb, :preview, 'public', :now, :now)"
            ),
            {
                "id": model_id,
                "slug": slug,
                "title": title,
                "desc": description,
                "cat_id": category_id,
                "auth_id": author_id,
                "lic_id": license_id,
                "thumb": f"https://cdn.formnexa.dev/thumbs/{slug}.jpg",
                "preview": f"previews/{slug}.jpg",
                "now": now,
            },
        )


def downgrade() -> None:
    # Drop in reverse dependency order to respect foreign keys.
    op.drop_table("collection_models")
    op.drop_table("collections")
    op.drop_table("model_files")
    op.drop_table("models")
    op.drop_table("licenses")
    op.drop_table("categories")
    op.drop_table("authors")