"""Private per-account subscriptions to creators."""
import sqlalchemy as sa
from alembic import op

revision = "0013_creator_follows"
down_revision = "0012_project_releases"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "creator_follows",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("author_id", sa.BigInteger, sa.ForeignKey("authors.id", ondelete="CASCADE"), primary_key=True),
    )


def downgrade():
    op.drop_table("creator_follows")
