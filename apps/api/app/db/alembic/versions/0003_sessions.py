"""0003 — expose the public session table as ``sessions``.

PHASE 1.4.1 names the public tables ``users``, ``sessions``,
``auth_tokens`` and ``auth_audit_events``.  The 0002 migration (kept for
historical applications that already stamped that revision) created
``auth_sessions``.  This revision renames that table without losing rows.

The rename is implemented as create/copy/drop so it works on both SQLite
and PostgreSQL.  If a database is already on the final shape (or already
has a ``sessions`` table), the migration is a no-op.
"""
from alembic import op
import sqlalchemy as sa

revision: str = "0003_sessions"
down_revision: str | None = "0002_auth"
branch_labels: str | None = None
depends_on: str | None = None


def _table_exists(bind, name: str) -> bool:
    return bool(sa.inspect(bind).has_table(name))


def _create_sessions() -> None:
    op.create_table(
        "sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("csrf_token", sa.String(length=128), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=32), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.CheckConstraint(
            "length(token_hash) > 0", name="ck_sessions_token_hash_not_blank"
        ),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index(
        "ix_sessions_token_hash", "sessions", ["token_hash"], unique=True
    )
    op.create_index(
        "ix_sessions_user_expires", "sessions", ["user_id", "expires_at"]
    )


def upgrade() -> None:
    bind = op.get_bind()

    # Fresh chain: 0002 created auth_sessions, so move its rows to the
    # public table name and drop the legacy table.
    if _table_exists(bind, "sessions"):
        return
    if not _table_exists(bind, "auth_sessions"):
        return

    _create_sessions()
    op.execute(
        """
        INSERT INTO sessions (
            id, user_id, token_hash, csrf_token, ip_address, user_agent,
            created_at, last_seen_at, expires_at, revoked_at, revoked_reason
        )
        SELECT
            id, user_id, token_hash, csrf_token, ip_address, user_agent,
            created_at, last_seen_at, expires_at, revoked_at, revoked_reason
        FROM auth_sessions
        """
    )
    op.drop_table("auth_sessions")


def downgrade() -> None:
    # Returning to the 0002 shape means removing the public table.  The
    # legacy table is intentionally not recreated: 0002's downgrade drops
    # both names if present.
    bind = op.get_bind()
    if _table_exists(bind, "sessions"):
        op.drop_table("sessions")