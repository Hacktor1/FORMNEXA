"""Give new collections a private owner. Do not claim legacy collections."""
from alembic import op
import sqlalchemy as sa

revision = "0016_saved_lists"
down_revision = "0015_discussions"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("INSERT INTO id_sequences (name, value) SELECT 'collections', COALESCE(MAX(id), 0) FROM collections")
    op.create_table("collection_access",
        sa.Column("collection_id", sa.BigInteger, sa.ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("public", sa.Boolean, nullable=False))
    op.create_table("collection_projects",
        sa.Column("collection_id", sa.BigInteger, sa.ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("project_id", sa.BigInteger, sa.ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True))


def downgrade():
    op.drop_table("collection_projects")
    op.drop_table("collection_access")
    op.execute("DELETE FROM id_sequences WHERE name='collections'")
