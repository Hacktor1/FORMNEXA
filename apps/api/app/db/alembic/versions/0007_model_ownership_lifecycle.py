"""0007 — model ownership and lifecycle (PHASE 1.8A)

Additive migration for owner-aware models.  Legacy rows are backfilled as
published/public with NULL ownership; new rows default to draft/private through
the model defaults and the status server default.  The migration is SQLite and
PostgreSQL compatible: SQLite uses batch table rebuilds because it cannot add a
NOT NULL column or a check constraint in place.
"""

from alembic import op
import sqlalchemy as sa


revision = "0007_model_ownership_lifecycle"
down_revision = "0006_project_catalog"
branch_labels = None
depends_on = None


def _is_sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    if _is_sqlite():
        with op.batch_alter_table("models", recreate="always") as batch_op:
            batch_op.add_column(
                sa.Column(
                    "owner_user_id",
                    sa.Integer(),
                    sa.ForeignKey(
                        "users.id",
                        ondelete="CASCADE",
                        name="fk_models_owner_user_id_users",
                    ),
                    nullable=True,
                )
            )
            batch_op.add_column(
                sa.Column(
                    "status",
                    sa.String(20),
                    nullable=False,
                    server_default="draft",
                )
            )
            batch_op.alter_column(
                "visibility",
                existing_type=sa.String(20),
                nullable=False,
                server_default="private",
            )
            batch_op.create_check_constraint(
                "ck_models_status_valid",
                "status IN ('draft', 'published')",
            )
            batch_op.create_check_constraint(
                "ck_models_visibility_valid",
                "visibility IN ('private', 'unlisted', 'public')",
            )
            batch_op.create_index("ix_models_owner_user_id", ["owner_user_id"])
            batch_op.create_index(
                "ix_models_status_visibility", ["status", "visibility"]
            )
            batch_op.create_index("ix_models_updated_at", ["updated_at"])
    else:
        op.add_column(
            "models",
            sa.Column(
                "owner_user_id",
                sa.Integer(),
                sa.ForeignKey(
                    "users.id",
                    ondelete="CASCADE",
                    name="fk_models_owner_user_id_users",
                ),
                nullable=True,
            ),
        )
        op.add_column(
            "models",
            sa.Column(
                "status",
                sa.String(20),
                nullable=False,
                server_default="draft",
            ),
        )
        op.alter_column(
            "models",
            "visibility",
            existing_type=sa.String(20),
            nullable=False,
            server_default="private",
        )
        op.create_check_constraint(
            "ck_models_status_valid",
            "models",
            "status IN ('draft', 'published')",
        )
        op.create_check_constraint(
            "ck_models_visibility_valid",
            "models",
            "visibility IN ('private', 'unlisted', 'public')",
        )
        op.create_index("ix_models_owner_user_id", "models", ["owner_user_id"])
        op.create_index(
            "ix_models_status_visibility", "models", ["status", "visibility"]
        )
        op.create_index("ix_models_updated_at", "models", ["updated_at"])

    # Every row that predates ownership is a curated legacy/public entry.  Keep
    # ownership NULL so ordinary users can never claim or modify them.
    op.execute(
        "UPDATE models SET owner_user_id = NULL, status = 'published', "
        "visibility = 'public'"
    )

    if _is_sqlite():
        with op.batch_alter_table("model_files", recreate="always") as batch_op:
            batch_op.add_column(sa.Column("mime_type", sa.String(127), nullable=True))
            batch_op.add_column(
                sa.Column(
                    "purpose",
                    sa.String(20),
                    nullable=False,
                    server_default="primary",
                )
            )
            batch_op.add_column(
                sa.Column(
                    "is_current",
                    sa.Boolean,
                    nullable=False,
                    server_default=sa.text("1"),
                )
            )
            batch_op.add_column(
                sa.Column(
                    "superseded_at",
                    sa.DateTime(timezone=True),
                    nullable=True,
                )
            )
            batch_op.create_check_constraint(
                "ck_model_files_purpose_valid",
                "purpose IN ('preview', 'primary', 'thumbnail', 'source')",
            )
            batch_op.create_check_constraint(
                "ck_model_files_superseded_not_current",
                "superseded_at IS NULL OR is_current = false",
            )
            batch_op.create_index(
                "ix_model_files_purpose_current",
                ["model_id", "purpose", "is_current"],
            )
    else:
        op.add_column("model_files", sa.Column("mime_type", sa.String(127), nullable=True))
        op.add_column(
            "model_files",
            sa.Column(
                "purpose",
                sa.String(20),
                nullable=False,
                server_default="primary",
            ),
        )
        op.add_column(
            "model_files",
            sa.Column(
                "is_current",
                sa.Boolean,
                nullable=False,
                server_default=sa.text("false"),
            ),
        )
        op.add_column(
            "model_files",
            sa.Column(
                "superseded_at",
                sa.DateTime(timezone=True),
                nullable=True,
            ),
        )
        op.create_check_constraint(
            "ck_model_files_purpose_valid",
            "model_files",
            "purpose IN ('preview', 'primary', 'thumbnail', 'source')",
        )
        op.create_check_constraint(
            "ck_model_files_superseded_not_current",
            "model_files",
            "superseded_at IS NULL OR is_current = false",
        )
        op.create_index(
            "ix_model_files_purpose_current",
            "model_files",
            ["model_id", "purpose", "is_current"],
        )

    # Existing file rows (if any) have no purpose/state yet; make them the
    # current primary so a pre-existing catalog entry remains valid.
    current_value = "1" if _is_sqlite() else "true"
    op.execute(
        f"UPDATE model_files SET purpose = 'primary', is_current = {current_value}, "
        "superseded_at = NULL"
    )

    # Portable bigint identity sequence for owner-created models.  Models use
    # explicit ids from the seed, so the sequence must start above them.
    op.execute(
        "INSERT INTO id_sequences (name, value) "
        "SELECT 'models', COALESCE(MAX(id), 0) FROM models"
    )


def downgrade() -> None:
    op.drop_index("ix_model_files_purpose_current", table_name="model_files")
    if _is_sqlite():
        with op.batch_alter_table("model_files", recreate="always") as batch_op:
            batch_op.drop_constraint(
                "ck_model_files_superseded_not_current", type_="check"
            )
            batch_op.drop_constraint(
                "ck_model_files_purpose_valid", type_="check"
            )
            batch_op.drop_column("superseded_at")
            batch_op.drop_column("is_current")
            batch_op.drop_column("purpose")
            batch_op.drop_column("mime_type")
    else:
        op.drop_constraint(
            "ck_model_files_superseded_not_current",
            "model_files",
            type_="check",
        )
        op.drop_constraint(
            "ck_model_files_purpose_valid",
            "model_files",
            type_="check",
        )
        op.drop_column("model_files", "superseded_at")
        op.drop_column("model_files", "is_current")
        op.drop_column("model_files", "purpose")
        op.drop_column("model_files", "mime_type")

    op.drop_index("ix_models_updated_at", table_name="models")
    op.drop_index("ix_models_status_visibility", table_name="models")
    op.drop_index("ix_models_owner_user_id", table_name="models")
    if _is_sqlite():
        with op.batch_alter_table("models", recreate="always") as batch_op:
            batch_op.drop_constraint("ck_models_status_valid", type_="check")
            batch_op.drop_constraint("ck_models_visibility_valid", type_="check")
            batch_op.drop_column("status")
            batch_op.drop_column("owner_user_id")
    else:
        op.drop_constraint("ck_models_visibility_valid", "models", type_="check")
        op.drop_constraint("ck_models_status_valid", "models", type_="check")
        op.drop_column("models", "owner_user_id")
        op.drop_column("models", "status")

    op.execute("DELETE FROM id_sequences WHERE name = 'models'")
