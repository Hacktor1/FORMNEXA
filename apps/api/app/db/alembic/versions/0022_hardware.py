"""Optional revision-scoped technical records."""
from alembic import op
import sqlalchemy as sa

revision = "0022_hardware"
down_revision = "0021_erasure"
branch_labels = depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("hardware", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("projects", "hardware")
