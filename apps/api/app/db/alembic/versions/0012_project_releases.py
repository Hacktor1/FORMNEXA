"""Append-only public publication records. Existing rows keep their assignments."""
import sqlalchemy as sa
from alembic import op

revision = "0012_project_releases"
down_revision = "0011_license_terms"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("lineage", sa.JSON(), nullable=True))
    op.create_table(
        "project_releases",
        sa.Column("project_id", sa.BigInteger, sa.ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("number", sa.Integer, primary_key=True),
        sa.Column("snapshot", sa.JSON, nullable=False),
    )

    if op.get_bind().dialect.name == "sqlite":
        op.execute("""CREATE TRIGGER immutable_release BEFORE UPDATE ON project_releases
                    BEGIN SELECT RAISE(ABORT, 'immutable project release'); END""")
    else:
        op.execute("""CREATE FUNCTION immutable_release() RETURNS trigger LANGUAGE plpgsql
                    AS $$ BEGIN RAISE EXCEPTION 'immutable project release'; END; $$""")
        op.execute("""CREATE TRIGGER immutable_release BEFORE UPDATE ON project_releases
                    FOR EACH ROW EXECUTE FUNCTION immutable_release()""")


def downgrade():
    op.drop_table("project_releases")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION immutable_release()")
    op.drop_column("projects", "lineage")
