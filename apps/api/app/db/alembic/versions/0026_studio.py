"""One owner-only Studio working copy per project."""
from alembic import op
import sqlalchemy as sa

revision = "0026_studio"
down_revision = "0025_guide"
branch_labels = depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("studio", sa.JSON(), nullable=True))
    op.add_column("projects", sa.Column("studio_revision", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("projects", "studio_revision")
    op.drop_column("projects", "studio")
