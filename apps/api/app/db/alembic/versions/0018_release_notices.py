"""Owner notices live outside immutable release records."""
from alembic import op
import sqlalchemy as sa

revision = "0018_release_notices"
down_revision = "0017_release_files"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("release_notices", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("projects", "release_notices")
