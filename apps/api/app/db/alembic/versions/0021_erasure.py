"""Retired attribution routes and retryable blob deletion."""
from alembic import op
import sqlalchemy as sa

revision = "0021_erasure"
down_revision = "0020_contributions"
branch_labels = depends_on = None


def upgrade():
    op.create_table("pending_purges", sa.Column("key", sa.String(512), primary_key=True))
    op.create_table("retired_slugs", sa.Column("kind", sa.String(16), primary_key=True),
                    sa.Column("slug", sa.String(220), primary_key=True))


def downgrade():
    if not op.get_context().as_sql:
        for table in ("pending_purges", "retired_slugs"):
            if op.get_bind().execute(sa.text(f"SELECT 1 FROM {table} LIMIT 1")).first():
                raise RuntimeError("Cannot discard pending purges or reserved routes")
    op.drop_table("retired_slugs")
    op.drop_table("pending_purges")
