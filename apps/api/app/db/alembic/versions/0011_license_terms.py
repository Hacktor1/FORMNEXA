"""Correct the original Creative Commons flags without replacing license rows."""
import sqlalchemy as sa
from alembic import op

revision = "0011_license_terms"
down_revision = "0010_reports"
branch_labels = None
depends_on = None


def _set_flags(corrected: bool):
    for code, commercial in (("BY", True), ("BY-SA", True), ("BY-NC", False)):
        op.get_bind().execute(sa.text(
            "UPDATE licenses SET commercial_use = :allowed "
            "WHERE name = :name AND source_url = :url"
        ), dict(allowed=corrected and commercial, name=f"CC {code} 4.0",
                url=f"https://creativecommons.org/licenses/{code.lower()}/4.0/"))


def upgrade():
    _set_flags(True)


def downgrade():
    _set_flags(False)
