"""Version 0002 — accounts, sessions, single-use tokens and audit (PHASE 1.4).

Adds the minimum authentication schema:

* users — email-unique accounts with Argon2id password hashes
* auth_sessions — opaque browser sessions, token hash only
* auth_tokens — single-use e-mail verification / password reset tokens
* auth_audit_events — append-only authentication audit trail

No password hashes or raw tokens are ever exposed by these tables.
"""
from alembic import op
import sqlalchemy as sa

revision: str = "0002_auth"
down_revision: str | None = "0001_init"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # ── users ───────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("length(email) > 0", name="ck_users_email_not_blank"),
        sa.CheckConstraint(
            "length(password_hash) > 0", name="ck_users_password_hash_not_blank"
        ),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # ── auth_sessions ───────────────────────────────────────────
    op.create_table(
        "auth_sessions",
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
            "length(token_hash) > 0", name="ck_auth_session_token_hash_not_blank"
        ),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_index(
        "ix_auth_sessions_token_hash",
        "auth_sessions",
        ["token_hash"],
        unique=True,
    )
    op.create_index(
        "ix_auth_sessions_user_expires", "auth_sessions", ["user_id", "expires_at"]
    )

    # ── auth_tokens ─────────────────────────────────────────────
    op.create_table(
        "auth_tokens",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.CheckConstraint(
            "purpose IN ('email_verification', 'password_reset')",
            name="ck_auth_tokens_purpose",
        ),
        sa.CheckConstraint(
            "length(token_hash) > 0", name="ck_auth_token_hash_not_blank"
        ),
    )
    op.create_index("ix_auth_tokens_user_id", "auth_tokens", ["user_id"])
    op.create_index(
        "ix_auth_tokens_token_hash", "auth_tokens", ["token_hash"], unique=True
    )
    op.create_index(
        "ix_auth_tokens_user_purpose", "auth_tokens", ["user_id", "purpose"]
    )

    # ── auth_audit_events ───────────────────────────────────────
    op.create_table(
        "auth_audit_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("event_type", sa.String(length=60), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column("details", sa.Text(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.CheckConstraint(
            "length(event_type) > 0", name="ck_auth_audit_event_type_not_blank"
        ),
    )
    op.create_index("ix_auth_audit_events_user_id", "auth_audit_events", ["user_id"])
    op.create_index(
        "ix_auth_audit_events_type_created",
        "auth_audit_events",
        ["event_type", "created_at"],
    )
    op.create_index(
        "ix_auth_audit_events_created_at", "auth_audit_events", ["created_at"]
    )


def downgrade() -> None:
    def drop_if_exists(name: str) -> None:
        if sa.inspect(op.get_bind()).has_table(name):
            op.drop_table(name)

    # 0003 may have renamed auth_sessions to sessions before being
    # downgraded again; tolerate either public table name.
    drop_if_exists("auth_audit_events")
    drop_if_exists("auth_tokens")
    drop_if_exists("sessions")
    drop_if_exists("auth_sessions")
    drop_if_exists("users")