"""Private moderation queue. No changes to existing content."""
import sqlalchemy as sa
from alembic import op

revision = "0010_reports"
down_revision = "0009_scan_quarantine"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "content_reports",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("reporter_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("kind", sa.String(12), nullable=False),
        sa.Column("target_id", sa.BigInteger, nullable=False),
        sa.Column("slug", sa.String(256), nullable=False),
        sa.Column("reason", sa.String(20), nullable=False),
        sa.Column("details", sa.String(1000), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("reviewer", sa.String(100)),
        sa.CheckConstraint("kind IN ('model','project')", name="ck_report_kind"),
        sa.CheckConstraint("status IN ('open','dismissed','unpublished')", name="ck_report_status"),
    )
    op.create_index("ix_report_queue", "content_reports", ["status", "id"])
    op.create_index("uq_report_open", "content_reports", ["reporter_id", "kind", "target_id"],
                    unique=True, sqlite_where=sa.text("status = 'open'"),
                    postgresql_where=sa.text("status = 'open'"))


def downgrade():
    op.drop_table("content_reports")
