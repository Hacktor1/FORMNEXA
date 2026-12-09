"""0004 — creator identities and the first Project entity (PHASE 1.5.1).

Extends the public ``authors`` table with an optional account link, a public
slug and a website.  Legacy authors stay valid with NULLs in the new columns;
their existing ``models.author_id`` references are untouched.

A new ``projects`` table stores a creator's project with an explicit owner
(account), creator profile, status and visibility.  ``upstream_project_id`` is
a nullable self-reference reserved for future forks/lineage.

Migration notes:
* New columns are nullable, so the five seed authors are preserved without a
  data rewrite.  ``users.id`` is an integer and ``authors.id`` is a bigint;
  ``projects.owner_user_id`` therefore mirrors ``users.id``.
* The unique indexes allow multiple NULL slugs/user_ids (legacy authors) while
  enforcing at most one creator profile per account and one project slug.
* SQLite receives ordinary ADD COLUMN/CREATE TABLE operations; the table is
  created with foreign keys and check constraints so PostgreSQL 17 and SQLite
  share the same invariants.
"""
from alembic import op
import sqlalchemy as sa

revision: str = "0004_creators_projects"
down_revision: str | None = "0003_sessions"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # ── authors: optional account-linked public creator identity ───────
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        # SQLite cannot ADD COLUMN with an inline REFERENCES constraint, and it
        # cannot add a foreign key later.  Batch mode rebuilds the small authors
        # table once; recreate the display-name index afterwards.
        with op.batch_alter_table("authors", recreate="always") as batch_op:
            batch_op.add_column(sa.Column("slug", sa.String(length=120), nullable=True))
            batch_op.add_column(
                sa.Column(
                    "user_id",
                    sa.Integer(),
                    sa.ForeignKey(
                        "users.id",
                        ondelete="CASCADE",
                        name="fk_authors_user_id_users",
                    ),
                    nullable=True,
                )
            )
            batch_op.add_column(sa.Column("website", sa.String(length=512), nullable=True))
    else:
        op.add_column(
            "authors",
            sa.Column("slug", sa.String(length=120), nullable=True),
        )
        op.add_column(
            "authors",
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey(
                        "users.id",
                        ondelete="CASCADE",
                        name="fk_authors_user_id_users",
                    ),
                nullable=True,
            ),
        )
        op.add_column(
            "authors",
            sa.Column("website", sa.String(length=512), nullable=True),
        )
    # Multiple legacy authors may have NULL slug/user_id; the unique indexes
    # still enforce uniqueness for account-linked creators and new profiles.
    op.create_index("ix_authors_slug", "authors", ["slug"], unique=True)
    op.create_index("ix_authors_user_id", "authors", ["user_id"], unique=True)

    # ── projects ───────────────────────────────────────────────────────
    op.create_table(
        "projects",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("slug", sa.String(length=220), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("owner_user_id", sa.Integer(), nullable=False),
        sa.Column("creator_author_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'draft'"),
        ),
        sa.Column(
            "visibility",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'private'"),
        ),
        sa.Column("upstream_project_id", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
            ondelete="CASCADE",
            name="fk_projects_owner_user_id_users",
        ),
        sa.ForeignKeyConstraint(
            ["creator_author_id"],
            ["authors.id"],
            ondelete="RESTRICT",
            name="fk_projects_creator_author_id_authors",
        ),
        sa.ForeignKeyConstraint(
            ["upstream_project_id"],
            ["projects.id"],
            ondelete="RESTRICT",
            name="fk_projects_upstream_project_id_projects",
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published')",
            name="ck_projects_status_valid",
        ),
        sa.CheckConstraint(
            "visibility IN ('private', 'unlisted', 'public')",
            name="ck_projects_visibility_valid",
        ),
        sa.CheckConstraint(
            "length(title) > 0",
            name="ck_projects_title_not_blank",
        ),
    )
    op.create_index("ix_projects_slug", "projects", ["slug"], unique=True)
    op.create_index("ix_projects_owner_user_id", "projects", ["owner_user_id"])
    op.create_index(
        "ix_projects_creator_author_id", "projects", ["creator_author_id"]
    )
    op.create_index("ix_projects_upstream_project_id", "projects", ["upstream_project_id"])
    op.create_index("ix_projects_status", "projects", ["status"])
    op.create_index("ix_projects_visibility", "projects", ["visibility"])
    op.create_index("ix_projects_status_visibility", "projects", ["status", "visibility"])

    # ── portable bigint identity sequences ────────────────────────────
    # SQLite does not auto-increment BIGINT PRIMARY KEY columns, while
    # PostgreSQL would need explicit serial sequences.  One table keeps both
    # dialects identical; seed values preserve the five legacy author ids.
    op.execute(
        """
        CREATE TABLE id_sequences (
            name VARCHAR(64) PRIMARY KEY,
            value BIGINT NOT NULL
        )
        """
    )
    op.execute(
        """
        INSERT INTO id_sequences (name, value)
        SELECT 'authors', COALESCE(MAX(id), 0) FROM authors
        """
    )
    op.execute(
        """
        INSERT INTO id_sequences (name, value)
        SELECT 'projects', COALESCE(MAX(id), 0) FROM projects
        """
    )


def downgrade() -> None:
    op.drop_table("id_sequences")
    op.drop_table("projects")
    op.drop_index("ix_authors_slug", table_name="authors")
    op.drop_index("ix_authors_user_id", table_name="authors")
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        # SQLite cannot DROP COLUMN while the column is part of the table's
        # foreign key definition; batch rebuild removes the column and its FK
        # together.  PostgreSQL can drop each column directly and has no such
        # limitation, so a batch rebuild there would fail on dependent FKs.
        with op.batch_alter_table("authors", recreate="always") as batch_op:
            batch_op.drop_column("website")
            batch_op.drop_column("slug")
            batch_op.drop_column("user_id")
    else:
        op.drop_column("authors", "website")
        op.drop_column("authors", "slug")
        op.drop_column("authors", "user_id")