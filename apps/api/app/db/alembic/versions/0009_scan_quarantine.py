"""PHASE 1.9C: scan state, quarantine storage and audit metadata.

Existing rows are deliberately moved to ``pending`` and ``quarantine`` storage.
The migration never marks historical content clean: the scan worker must
re-scan every pre-scan row before any public endpoint can serve it.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0009_scan_quarantine"
down_revision = "0008_model_files_storage"
branch_labels = None
depends_on = None


SCAN_STATES = "IN ('pending', 'scanning', 'clean', 'infected', 'failed')"
ROOTS = "IN ('approved', 'quarantine')"


def _add_scan_columns(batch, table: str) -> None:
    batch.add_column(sa.Column("scan_state", sa.String(16), nullable=False,
                               server_default="pending"))
    batch.add_column(sa.Column("scan_started_at", sa.DateTime(timezone=True),
                               nullable=True))
    batch.add_column(sa.Column("scan_completed_at", sa.DateTime(timezone=True),
                               nullable=True))
    batch.add_column(sa.Column("scan_id", sa.String(64), nullable=True))
    batch.add_column(sa.Column("scan_engine", sa.String(64), nullable=True))
    batch.add_column(sa.Column("scan_version", sa.String(128), nullable=True))
    batch.add_column(sa.Column("scan_result", sa.String(64), nullable=True))
    batch.add_column(sa.Column("scan_error", sa.String(200), nullable=True))
    batch.add_column(sa.Column("scan_attempts", sa.Integer(), nullable=False,
                              server_default="0"))
    batch.add_column(sa.Column("scan_next_attempt_at", sa.DateTime(timezone=True),
                              nullable=True))
    batch.add_column(sa.Column("scan_lease_expires_at", sa.DateTime(timezone=True),
                              nullable=True))
    batch.add_column(sa.Column("storage_root", sa.String(16), nullable=False,
                              server_default="approved"))
    batch.create_check_constraint(
        f"ck_{table}_scan_state_valid", f"scan_state {SCAN_STATES}"
    )
    batch.create_check_constraint(
        f"ck_{table}_storage_root_valid", f"storage_root {ROOTS}"
    )


def upgrade() -> None:
    with op.batch_alter_table("project_assets") as batch_op:
        _add_scan_columns(batch_op, "project_assets")
        batch_op.create_index("ix_project_assets_project_scan",
                             ["project_id", "scan_state"])
        batch_op.create_index("ix_project_assets_scan_state_id",
                             ["scan_state", "id"])

    with op.batch_alter_table("model_files") as batch_op:
        _add_scan_columns(batch_op, "model_files")
        batch_op.create_index("ix_model_files_model_scan",
                             ["model_id", "scan_state"])
        batch_op.create_index("ix_model_files_scan_state_id",
                             ["scan_state", "id"])

    # Legacy rows have no scanner verdict.  Keep them out of approved storage
    # until the worker re-scans them; the default root alone is not enough if
    # an application wrote a row between the ALTER and the UPDATE.
    op.execute("UPDATE project_assets SET scan_state='pending', storage_root='quarantine'")
    op.execute("UPDATE model_files SET scan_state='pending', storage_root='quarantine'")


def downgrade() -> None:
    with op.batch_alter_table("model_files") as batch_op:
        batch_op.drop_index("ix_model_files_scan_state_id")
        batch_op.drop_index("ix_model_files_model_scan")
        batch_op.drop_constraint("ck_model_files_scan_state_valid")
        batch_op.drop_constraint("ck_model_files_storage_root_valid")
        for column in (
            "storage_root",
            "scan_lease_expires_at",
            "scan_next_attempt_at",
            "scan_attempts",
            "scan_error",
            "scan_result",
            "scan_version",
            "scan_engine",
            "scan_id",
            "scan_completed_at",
            "scan_started_at",
            "scan_state",
        ):
            batch_op.drop_column(column)

    with op.batch_alter_table("project_assets") as batch_op:
        batch_op.drop_index("ix_project_assets_scan_state_id")
        batch_op.drop_index("ix_project_assets_project_scan")
        batch_op.drop_constraint("ck_project_assets_scan_state_valid")
        batch_op.drop_constraint("ck_project_assets_storage_root_valid")
        for column in (
            "storage_root",
            "scan_lease_expires_at",
            "scan_next_attempt_at",
            "scan_attempts",
            "scan_error",
            "scan_result",
            "scan_version",
            "scan_engine",
            "scan_id",
            "scan_completed_at",
            "scan_started_at",
            "scan_state",
        ):
            batch_op.drop_column(column)