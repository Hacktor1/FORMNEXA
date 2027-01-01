"""Optional Google subject and short-lived browser challenges."""
from alembic import op
import sqlalchemy as sa

revision = "0014_google_identity"
down_revision = "0013_creator_follows"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("google_sub", sa.String(255), nullable=True))
    op.create_index("ix_users_google_sub", "users", ["google_sub"], unique=True)
    op.create_table(
        "google_challenges",
        sa.Column("nonce", sa.String(64), primary_key=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )


def downgrade():
    op.drop_table("google_challenges")
    op.drop_index("ix_users_google_sub", table_name="users")
    op.drop_column("users", "google_sub")
