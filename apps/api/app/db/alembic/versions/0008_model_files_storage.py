"""0008 — model file storage keys and serialized quota locks (PHASE 1.8B).

Adds the opaque server-side storage key used by real model uploads, backfills
one current primary per model so the new partial unique index is valid, and
creates a per-user quota lock row.  The migration is SQLite and PostgreSQL
compatible.
"""

from alembic import op
import sqlalchemy as sa


revision = "0008_model_files_storage"
down_revision = "0007_model_ownership_lifecycle"
branch_labels = None
depends_on = None


def _is_sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    op.add_column(
        "model_files",
        sa.Column("storage_key", sa.String(512), nullable=True),
    )
    op.create_index(
        "uq_model_files_storage_key",
        "model_files",
        ["storage_key"],
        unique=True,
    )

    # 0007 marked every pre-existing file row as a current primary.  Keep the
    # newest row per model and mark the rest superseded before adding the
    # partial unique index.
    is_current_false = 0 if _is_sqlite() else False
    is_current_true = 1 if _is_sqlite() else True
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            UPDATE model_files
            SET is_current = :is_current_false,
                superseded_at = COALESCE(superseded_at, CURRENT_TIMESTAMP)
            WHERE purpose = 'primary'
              AND is_current = :is_current_true
              AND id NOT IN (
                  SELECT MAX(id)
                  FROM model_files
                  WHERE purpose = 'primary' AND is_current = :is_current_true
                  GROUP BY model_id
              )
            """
        ),
        {
            "is_current_false": is_current_false,
            "is_current_true": is_current_true,
        },
    )

    op.create_index(
        "uq_model_files_one_current_primary",
        "model_files",
        ["model_id"],
        unique=True,
        postgresql_where=sa.text("purpose = 'primary' AND is_current"),
        sqlite_where=sa.text("purpose = 'primary' AND is_current"),
    )

    # The ORM does not need this table for querying; the upload service uses a
    # dialect-neutral upsert to take a per-user write lock.  A row per user is
    # created lazily by that upsert.
    op.create_table(
        "quota_locks",
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )

    # ModelFile ids come from the portable sequence table, like models and
    # project_assets.  Seed it from existing rows so legacy inserts cannot
    # collide with an explicit id.
    op.execute(
        """
        INSERT INTO id_sequences (name, value)
        SELECT 'model_files', COALESCE(MAX(id), 0)
        FROM model_files
        WHERE NOT EXISTS (
            SELECT 1 FROM id_sequences WHERE name = 'model_files'
        )
        """
    )


def downgrade() -> None:
    op.drop_index(
        "uq_model_files_one_current_primary",
        table_name="model_files",
    )
    op.drop_index("uq_model_files_storage_key", table_name="model_files")
    op.drop_table("quota_locks")
    op.execute("DELETE FROM id_sequences WHERE name = 'model_files'")

    if _is_sqlite():
        with op.batch_alter_table("model_files", recreate="always") as batch_op:
            batch_op.drop_column("storage_key")
    else:
        op.drop_column("model_files", "storage_key")