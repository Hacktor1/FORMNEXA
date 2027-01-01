"""Retain explicitly archived approved blobs under their original quota."""
from alembic import op
import sqlalchemy as sa

revision = "0017_release_files"
down_revision = "0016_saved_lists"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("project_assets", sa.Column("archived", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM project_assets WHERE archived")):
        raise RuntimeError("Restore or delete archived files before downgrading")
    op.drop_column("project_assets", "archived")
