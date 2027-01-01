"""Private opt-in activity."""
from alembic import op
import sqlalchemy as sa

revision = "0019_inbox"
down_revision = "0018_release_notices"
branch_labels = depends_on = None


def upgrade():
    op.create_table("inbox_settings",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("releases", sa.Boolean(), nullable=False),
        sa.Column("discussion", sa.Boolean(), nullable=False))
    op.create_table("notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.BigInteger(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("comment_id", sa.Integer(), sa.ForeignKey("project_comments.id", ondelete="CASCADE")),
        sa.Column("version", sa.Integer()),
        sa.Column("seen", sa.Boolean(), nullable=False))


def downgrade():
    op.drop_table("notifications")
    op.drop_table("inbox_settings")
