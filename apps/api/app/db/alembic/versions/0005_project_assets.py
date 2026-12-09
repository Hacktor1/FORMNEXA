"""project_assets — attach files to projects

Revision ID: 0005_project_assets
Revises: 0004_creators_projects
Create Date: 2026-12-09

Metadata-only storage.  File bytes live outside PostgreSQL in the configured
storage backend; this table only records the random internal key, validation
results and checksums.
"""

from alembic import op
import sqlalchemy as sa


revision = "0005_project_assets"
down_revision = "0004_creators_projects"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "project_assets",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column("project_id", sa.BigInteger, nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("storage_key", sa.String(512), nullable=False),
        sa.Column("asset_type", sa.String(40), nullable=False),
        sa.Column("format", sa.String(20), nullable=False),
        sa.Column("mime_type", sa.String(127), nullable=False),
        sa.Column("size_bytes", sa.BigInteger, nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("display_name", sa.String(220), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("sort_order", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(
            ("project_id",),
            ("projects.id",),
            name="fk_project_assets_project_id_projects",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "length(original_filename) > 0",
            name="ck_project_assets_original_filename_not_blank",
        ),
        sa.CheckConstraint("size_bytes > 0", name="ck_project_assets_size_positive"),
        sa.CheckConstraint(
            "length(sha256) = 64", name="ck_project_assets_sha256_length"
        ),
        sa.CheckConstraint(
            "asset_type IN ('3d_model', 'image')",
            name="ck_project_assets_asset_type_valid",
        ),
        sa.CheckConstraint(
            "format IN ('stl', '3mf', 'glb', 'jpg', 'png', 'webp')",
            name="ck_project_assets_format_valid",
        ),
    )
    op.create_index(
        "ix_project_assets_project_sort",
        "project_assets",
        ["project_id", "sort_order", "id"],
    )
    op.create_index(
        "ix_project_assets_storage_key",
        "project_assets",
        ["storage_key"],
        unique=True,
    )
    op.execute(
        "INSERT INTO id_sequences (name, value) "
        "SELECT 'project_assets', COALESCE(MAX(id), 0) FROM project_assets"
    )


def downgrade() -> None:
    op.drop_table("project_assets")
    op.execute("DELETE FROM id_sequences WHERE name = 'project_assets'")