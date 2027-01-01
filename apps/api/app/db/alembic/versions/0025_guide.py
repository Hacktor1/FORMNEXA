"""Optional project guide. Release snapshots keep each historical copy."""
from alembic import op
import sqlalchemy as sa

revision = "0025_guide"
down_revision = "0024_kicad"
branch_labels = depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("guide", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("projects", "guide")
