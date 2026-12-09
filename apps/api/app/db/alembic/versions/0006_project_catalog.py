"""0006 — project catalog metadata (PHASE 1.6)

Adds nullable category and license references to projects plus an updated_at
index for workspace recency and sorted discovery.  Existing projects remain
valid and simply inherit no category/license until a creator assigns one.
"""

from alembic import op
import sqlalchemy as sa


revision = "0006_project_catalog"
down_revision = "0005_project_assets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        # SQLite cannot add a column with an inline REFERENCES clause.  Batch
        # mode rebuilds the small projects table once and preserves data.
        with op.batch_alter_table("projects", recreate="always") as batch_op:
            batch_op.add_column(
                sa.Column(
                    "category_id",
                    sa.BigInteger(),
                    sa.ForeignKey(
                        "categories.id",
                        ondelete="SET NULL",
                        name="fk_projects_category_id_categories",
                    ),
                    nullable=True,
                )
            )
            batch_op.add_column(
                sa.Column(
                    "license_id",
                    sa.BigInteger(),
                    sa.ForeignKey(
                        "licenses.id",
                        ondelete="SET NULL",
                        name="fk_projects_license_id_licenses",
                    ),
                    nullable=True,
                )
            )
    else:
        op.add_column(
            "projects",
            sa.Column(
                "category_id",
                sa.BigInteger(),
                sa.ForeignKey(
                    "categories.id",
                    ondelete="SET NULL",
                    name="fk_projects_category_id_categories",
                ),
                nullable=True,
            ),
        )
        op.add_column(
            "projects",
            sa.Column(
                "license_id",
                sa.BigInteger(),
                sa.ForeignKey(
                    "licenses.id",
                    ondelete="SET NULL",
                    name="fk_projects_license_id_licenses",
                ),
                nullable=True,
            ),
        )

    op.create_index("ix_projects_category_id", "projects", ["category_id"])
    op.create_index("ix_projects_license_id", "projects", ["license_id"])
    op.create_index("ix_projects_updated_at", "projects", ["updated_at"])


def downgrade() -> None:
    op.drop_index("ix_projects_updated_at", table_name="projects")
    op.drop_index("ix_projects_license_id", table_name="projects")
    op.drop_index("ix_projects_category_id", table_name="projects")

    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("projects", recreate="always") as batch_op:
            batch_op.drop_column("license_id")
            batch_op.drop_column("category_id")
    else:
        op.drop_column("projects", "license_id")
        op.drop_column("projects", "category_id")