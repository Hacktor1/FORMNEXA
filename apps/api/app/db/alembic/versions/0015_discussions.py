"""Public project discussions with private reporting."""
from alembic import op
import sqlalchemy as sa

revision = "0015_discussions"
down_revision = "0014_google_identity"
branch_labels = None
depends_on = None


def kinds(values):
    with op.batch_alter_table("content_reports") as batch:
        batch.drop_constraint("ck_report_kind", type_="check")
        batch.create_check_constraint("ck_report_kind", f"kind IN ({values})")


def upgrade():
    kinds("'project','model','comment'")
    op.create_table("project_comments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("project_id", sa.BigInteger, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("author_id", sa.BigInteger, sa.ForeignKey("authors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("parent_id", sa.Integer, sa.ForeignKey("project_comments.id", ondelete="CASCADE"), index=True),
        sa.Column("version", sa.Integer),
        sa.Column("body", sa.String(2000), nullable=False),
        sa.Column("hidden", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sqlite_autoincrement=True)


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM content_reports WHERE kind='comment'")):
        raise RuntimeError("Preserve comment reports before downgrading")
    kinds("'project','model'")
    op.drop_table("project_comments")
