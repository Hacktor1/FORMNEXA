"""Classify project discussion roots without changing existing messages."""
from alembic import op
import sqlalchemy as sa

revision = "0020_contributions"
down_revision = "0019_inbox"
branch_labels = depends_on = None


def upgrade():
    op.add_column("project_comments", sa.Column("kind", sa.String(16), nullable=False, server_default="comment"))


def downgrade():
    op.drop_column("project_comments", "kind")
