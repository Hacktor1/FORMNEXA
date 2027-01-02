"""SQLAlchemy ORM models — FORMNEXA PHASE 0 (DB entities from the spec).

Entities implemented (PHASE 0):
    Model, ModelFile, Category, Author, License, Collection,
    CollectionModel.

All public attributes are plain data (no secrets, no internal paths).
"""
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.db.session import Base  # noqa: F401  (registers the Base)


class Author(Base):
    __tablename__ = "authors"

    id = Column(BigInteger, primary_key=True)
    display_name = Column(String(120), nullable=False, index=True)
    # Public creator identity.  ``slug`` is nullable for legacy authors that
    # predate accounts; ``user_id`` is unique and nullable so one account can
    # own at most one creator profile while legacy authors keep working.
    slug = Column(String(120), unique=True, index=True, nullable=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        unique=True,
        index=True,
    )
    website = Column(String(512))
    profile_image = Column(String(512))  # public-facing URL only
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = relationship("User", back_populates="creator", foreign_keys=[user_id])
    projects = relationship("Project", back_populates="creator")
    models = relationship("Model", back_populates="author", foreign_keys="Model.author_id")


class Category(Base):
    __tablename__ = "categories"

    id = Column(BigInteger, primary_key=True)
    name = Column(String(120), nullable=False, index=True)
    slug = Column(String(120), nullable=False, unique=True, index=True)
    parent_id = Column(
        BigInteger, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    parent = relationship("Category", remote_side=[id], backref="children")
    models = relationship("Model", back_populates="category", foreign_keys="Model.category_id")


class License(Base):
    __tablename__ = "licenses"

    id = Column(BigInteger, primary_key=True)
    name = Column(String(120), nullable=False)
    commercial_use = Column(Boolean, nullable=False, default=False)
    modification_allowed = Column(Boolean, nullable=False, default=False)
    attribution_required = Column(Boolean, nullable=False, default=True)
    source_url = Column(String(512))
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    models = relationship("Model", back_populates="license", foreign_keys="Model.license_id")


class Model(Base):
    """A catalog/model entry with a private owner and a draft/published lifecycle.

    Legacy rows keep ``owner_user_id IS NULL`` and are curated public entries.
    New API-created models are ``draft``/``private`` until an explicit publish
    transition.  The status/visibility checks and composite index keep the
    public query cheap and prevent invalid lifecycle states at the database
    level on both SQLite and PostgreSQL.
    """

    __tablename__ = "models"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'published')",
            name="ck_models_status_valid",
        ),
        CheckConstraint(
            "visibility IN ('private', 'unlisted', 'public')",
            name="ck_models_visibility_valid",
        ),
        Index("ix_models_owner_user_id", "owner_user_id"),
        Index("ix_models_status_visibility", "status", "visibility"),
        Index("ix_models_updated_at", "updated_at"),
    )

    id = Column(BigInteger, primary_key=True)
    slug = Column(String(220), nullable=False, unique=True, index=True)
    title = Column(String(220), nullable=False)
    description = Column(Text)
    category_id = Column(BigInteger, ForeignKey("categories.id"), nullable=True, index=True)
    author_id = Column(BigInteger, ForeignKey("authors.id"), nullable=True, index=True)
    license_id = Column(BigInteger, ForeignKey("licenses.id"), nullable=True, index=True)
    owner_user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    # public-facing references only (PHASE 3+ holds the actual files)
    thumbnail = Column(String(512))
    preview_file = Column(String(512))  # e.g. "previews/abc123.jpg"
    status = Column(String(20), nullable=False, default="draft")
    visibility = Column(String(20), nullable=False, default="private")
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    category = relationship("Category", back_populates="models")
    author = relationship("Author", back_populates="models")
    license = relationship("License", back_populates="models")
    owner = relationship(
        "User", back_populates="models", foreign_keys=[owner_user_id]
    )
    model_files = relationship(
        "ModelFile", back_populates="model", cascade="all, delete-orphan"
    )
    collection_models = relationship(
        "CollectionModel", back_populates="model", cascade="all, delete-orphan"
    )


class ModelFile(Base):
    """A file attached to a model.

    PHASE 1.8A adds only the lifecycle metadata needed by the upcoming upload
    phase: MIME type, purpose (preview/primary/thumbnail/source) and the
    current/superseded flag.  Binary bytes and storage paths remain outside
    the ORM public surface and are not serialized by the API.
    """

    __tablename__ = "model_files"
    __table_args__ = (
        CheckConstraint(
            "purpose IN ('preview', 'primary', 'thumbnail', 'source')",
            name="ck_model_files_purpose_valid",
        ),
        CheckConstraint(
            "scan_state IN ('pending', 'scanning', 'clean', 'infected', 'failed')",
            name="ck_model_files_scan_state_valid",
        ),
        CheckConstraint(
            "storage_root IN ('approved', 'quarantine')",
            name="ck_model_files_storage_root_valid",
        ),
        Index("ix_model_files_purpose_current", "model_id", "purpose", "is_current"),
        Index("ix_model_files_model_scan", "model_id", "scan_state"),
        Index("ix_model_files_scan_state_id", "scan_state", "id"),
        Index("uq_model_files_storage_key", "storage_key", unique=True),
    )

    id = Column(BigInteger, primary_key=True)
    model_id = Column(
        BigInteger, ForeignKey("models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    filename = Column(String(255), nullable=False)  # public filename only
    format = Column(String(20), nullable=False)  # glb | gltf | stl | 3mf | obj | step
    size = Column(BigInteger, nullable=False)
    # storage_key is the server-generated opaque key.  Legacy rows from
    # PHASE 1.8A still use storage_path; new uploads always use storage_key.
    storage_key = Column(String(512), nullable=True, index=True)
    # storage_path is intentionally NOT exposed via the API
    storage_path = Column(String(512))
    checksum = Column(String(128), nullable=False)  # sha-256 hash
    mime_type = Column(String(127), nullable=True)
    purpose = Column(String(20), nullable=False, default="primary")
    is_current = Column(Boolean, nullable=False, default=True)
    superseded_at = Column(DateTime(timezone=True), nullable=True)
    # PHASE 1.9C malware scanning/quarantine.  Existing rows are migrated to
    # pending; they are never assumed clean by the migration.
    scan_state = Column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    scan_started_at = Column(DateTime(timezone=True), nullable=True)
    scan_completed_at = Column(DateTime(timezone=True), nullable=True)
    scan_id = Column(String(64), nullable=True, index=True)
    scan_engine = Column(String(64), nullable=True)
    scan_version = Column(String(128), nullable=True)
    scan_result = Column(String(64), nullable=True)
    scan_error = Column(String(200), nullable=True)
    scan_attempts = Column(Integer, nullable=False, default=0, server_default="0")
    scan_next_attempt_at = Column(DateTime(timezone=True), nullable=True)
    scan_lease_expires_at = Column(DateTime(timezone=True), nullable=True)
    # Approved storage is publicly deliverable; quarantine is private and is
    # never exposed through a public URL or download endpoint.
    storage_root = Column(
        String(16), nullable=False, default="approved", server_default="approved"
    )
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    model = relationship("Model", back_populates="model_files")


class Project(Base):
    """A creator's project.  Status and visibility are deliberately separate.

    New projects are created as draft/private by the API.  Public discovery
    returns published projects with visibility ``public``; a published
    ``unlisted`` project is reachable by direct URL but is never listed.
    ``upstream_project_id`` is a nullable self-reference reserved for future
    fork/lineage support; no fork writes are exposed in this phase.
    """

    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'published')",
            name="ck_projects_status_valid",
        ),
        CheckConstraint(
            "visibility IN ('private', 'unlisted', 'public')",
            name="ck_projects_visibility_valid",
        ),
        CheckConstraint("length(title) > 0", name="ck_projects_title_not_blank"),
        Index("ix_projects_status_visibility", "status", "visibility"),
        Index("ix_projects_category_id", "category_id"),
        Index("ix_projects_license_id", "license_id"),
        Index("ix_projects_updated_at", "updated_at"),
    )

    id = Column(BigInteger, primary_key=True)
    title = Column(String(220), nullable=False)
    slug = Column(String(220), nullable=False, unique=True, index=True)
    summary = Column(Text)
    description = Column(Text)
    category_id = Column(
        BigInteger,
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    license_id = Column(
        BigInteger,
        ForeignKey("licenses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    owner_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    creator_author_id = Column(
        BigInteger,
        ForeignKey("authors.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status = Column(String(20), nullable=False, default="draft", index=True)
    visibility = Column(String(20), nullable=False, default="private", index=True)
    # Reserved for future fork/lineage support.  RESTRICT keeps an upstream
    # project deletable only when it has no derived projects yet.
    saved_in = relationship("CollectionProject", cascade="all, delete-orphan")
    comments = relationship("ProjectComment", cascade="all, delete-orphan")
    studio = Column(JSON, nullable=True)
    studio_revision = Column(Integer, nullable=False, server_default="0")
    guide = Column(JSON, nullable=True)
    hardware = Column(JSON, nullable=True)
    release_notices = Column(JSON, nullable=True)
    lineage = Column(JSON, nullable=True)
    releases = relationship("ProjectRelease", order_by="ProjectRelease.number.desc()", cascade="all, delete-orphan")
    upstream_project_id = Column(
        BigInteger,
        ForeignKey("projects.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    owner = relationship("User", back_populates="projects")
    creator = relationship("Author", back_populates="projects")
    category = relationship("Category")
    license = relationship("License")
    upstream = relationship(
        "Project",
        remote_side=[id],
        foreign_keys=[upstream_project_id],
    )
    assets = relationship(
        "ProjectAsset",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ProjectAsset.sort_order, ProjectAsset.id",
    )


class ProjectAsset(Base):
    """A file attached to a project.

    Content lives in the configured storage backend (local filesystem today,
    S3-compatible interface later); PostgreSQL only stores metadata, the random
    internal key, the validated MIME type and the SHA-256 checksum.
    """

    __tablename__ = "project_assets"
    archived = Column(Boolean, nullable=False, default=False)
    __table_args__ = (
        CheckConstraint(
            "length(original_filename) > 0",
            name="ck_project_assets_original_filename_not_blank",
        ),
        CheckConstraint("size_bytes > 0", name="ck_project_assets_size_positive"),
        CheckConstraint(
            "length(sha256) = 64", name="ck_project_assets_sha256_length"
        ),
        CheckConstraint(
            "asset_type IN ('3d_model', 'image', 'pcb', 'firmware')",
            name="ck_project_assets_asset_type_valid",
        ),
        CheckConstraint(
            "format IN ('stl', '3mf', 'glb', 'jpg', 'png', 'webp', 'kicad_pcb', 'hex', 'kicad_sch', 'kicad_mod')",
            name="ck_project_assets_format_valid",
        ),
        Index(
            "ix_project_assets_project_sort",
            "project_id",
            "sort_order",
            "id",
        ),
        Index("ix_project_assets_project_scan", "project_id", "scan_state"),
        Index("ix_project_assets_scan_state_id", "scan_state", "id"),
        Index("ix_project_assets_storage_key", "storage_key", unique=True),
    )

    id = Column(BigInteger, primary_key=True)
    project_id = Column(
        BigInteger,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_filename = Column(String(255), nullable=False)
    # Internal, random storage key.  Never exposed in API responses.
    storage_key = Column(String(512), nullable=False, unique=True)
    asset_type = Column(String(40), nullable=False)
    # Canonical format, independent of the original extension (e.g. .jpeg -> jpg).
    format = Column(String(20), nullable=False)
    mime_type = Column(String(127), nullable=False)
    size_bytes = Column(BigInteger, nullable=False)
    sha256 = Column(String(64), nullable=False)
    display_name = Column(String(220))
    description = Column(Text)
    sort_order = Column(Integer, nullable=False, default=0)
    # PHASE 1.9C malware scanning/quarantine; see ModelFile for the contract.
    scan_state = Column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    scan_started_at = Column(DateTime(timezone=True), nullable=True)
    scan_completed_at = Column(DateTime(timezone=True), nullable=True)
    scan_id = Column(String(64), nullable=True, index=True)
    scan_engine = Column(String(64), nullable=True)
    scan_version = Column(String(128), nullable=True)
    scan_result = Column(String(64), nullable=True)
    scan_error = Column(String(200), nullable=True)
    scan_attempts = Column(Integer, nullable=False, default=0, server_default="0")
    scan_next_attempt_at = Column(DateTime(timezone=True), nullable=True)
    scan_lease_expires_at = Column(DateTime(timezone=True), nullable=True)
    storage_root = Column(
        String(16), nullable=False, default="approved", server_default="approved"
    )
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    project = relationship("Project", back_populates="assets")


class Collection(Base):
    __tablename__ = "collections"

    id = Column(BigInteger, primary_key=True)
    title = Column(String(220), nullable=False)
    description = Column(Text)
    thumbnail = Column(String(512))
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    models = relationship(
        "CollectionModel", back_populates="collection", cascade="all, delete-orphan"
    )


class CollectionModel(Base):
    __tablename__ = "collection_models"

    collection_id = Column(
        BigInteger,
        ForeignKey("collections.id", ondelete="CASCADE"),
        primary_key=True,
    )
    model_id = Column(
        BigInteger, ForeignKey("models.id", ondelete="CASCADE"), primary_key=True
    )
    position = Column(Integer, nullable=False, default=0)

    collection = relationship("Collection", back_populates="models")
    model = relationship("Model", back_populates="collection_models")


class User(Base):
    """Account holder.  Passwords are stored only as Argon2id hashes."""

    __tablename__ = "users"
    google_sub = Column(String(255), unique=True, index=True, nullable=True)
    __table_args__ = (
        CheckConstraint("length(email) > 0", name="ck_users_email_not_blank"),
        CheckConstraint("length(password_hash) > 0", name="ck_users_password_hash_not_blank"),
    )

    id = Column(Integer, primary_key=True)
    email = Column(String(320), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    display_name = Column(String(120), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true")
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    sessions = relationship(
        "AuthSession", back_populates="user", cascade="all, delete-orphan"
    )
    auth_tokens = relationship(
        "AuthToken", back_populates="user", cascade="all, delete-orphan"
    )
    audit_events = relationship("AuthAuditEvent", back_populates="user")
    creator = relationship(
        "Author",
        back_populates="user",
        uselist=False,
        foreign_keys=[Author.user_id],
    )
    projects = relationship(
        "Project",
        back_populates="owner",
        cascade="all, delete-orphan",
    )
    models = relationship(
        "Model",
        back_populates="owner",
        cascade="all, delete-orphan",
    )


class StorageQuotaLock(Base):
    """Per-user row used to serialize storage-quota decisions.

    A row upsert takes a write lock on PostgreSQL and a database write lock on
    SQLite, so concurrent uploads cannot both pass the same quota check before
    either inserts its file.  The transaction commits or rolls back with the
    upload that holds the lock.
    """

    __tablename__ = "quota_locks"

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        onupdate=lambda: datetime.now(timezone.utc),
    )


class AuthSession(Base):
    """A browser session.  Only the SHA-256 hash of the token is stored."""

    __tablename__ = "sessions"
    __table_args__ = (
        Index("ix_sessions_user_expires", "user_id", "expires_at"),
        CheckConstraint(
            "length(token_hash) > 0", name="ck_sessions_token_hash_not_blank"
        ),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash = Column(String(128), nullable=False, unique=True, index=True)
    csrf_token = Column(String(128), nullable=False, index=True)
    ip_address = Column(String(64))
    user_agent = Column(String(512))
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    revoked_reason = Column(String(32))

    user = relationship("User", back_populates="sessions")


class AuthToken(Base):
    """Single-use email verification / password reset token."""

    __tablename__ = "auth_tokens"
    __table_args__ = (
        CheckConstraint(
            "purpose IN ('email_verification', 'password_reset')",
            name="ck_auth_tokens_purpose",
        ),
        Index("ix_auth_tokens_user_purpose", "user_id", "purpose"),
        CheckConstraint(
            "length(token_hash) > 0", name="ck_auth_token_hash_not_blank"
        ),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purpose = Column(String(32), nullable=False)
    token_hash = Column(String(128), nullable=False, unique=True, index=True)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    consumed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="auth_tokens")


class AuthAuditEvent(Base):
    """Append-only authentication audit trail.

    Only inserts are used by the application.  Rows intentionally remain
    after the user is deleted so that security history is not silently
    discarded; ``user_id`` is nullable for that reason.
    """

    __tablename__ = "auth_audit_events"
    __table_args__ = (
        Index("ix_auth_audit_events_type_created", "event_type", "created_at"),
        CheckConstraint(
            "length(event_type) > 0", name="ck_auth_audit_event_type_not_blank"
        ),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    event_type = Column(String(60), nullable=False)
    ip_address = Column(String(64))
    user_agent = Column(String(512))
    details = Column(Text, nullable=False, default="{}")
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    user = relationship("User", back_populates="audit_events")


class ContentReport(Base):
    __tablename__ = "content_reports"

    id = Column(Integer, primary_key=True)
    reporter_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    kind = Column(String(12), nullable=False)
    target_id = Column(BigInteger, nullable=False)
    slug = Column(String(256), nullable=False)
    reason = Column(String(20), nullable=False)
    details = Column(String(1000), nullable=False)
    status = Column(String(16), nullable=False, default="open")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    reviewed_at = Column(DateTime(timezone=True))
    reviewer = Column(String(100))


class ProjectRelease(Base):
    __tablename__ = "project_releases"

    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    number = Column(Integer, primary_key=True)
    snapshot = Column(JSON, nullable=False)


class CreatorFollow(Base):
    __tablename__ = "creator_follows"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    author_id = Column(BigInteger, ForeignKey("authors.id", ondelete="CASCADE"), primary_key=True)


class GoogleChallenge(Base):
    __tablename__ = "google_challenges"

    nonce = Column(String(64), primary_key=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)


class ProjectComment(Base):
    kind = Column(String(16), nullable=False, default="comment", server_default="comment")
    __tablename__ = "project_comments"
    id = Column(Integer, primary_key=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = Column(BigInteger, ForeignKey("authors.id", ondelete="CASCADE"), nullable=False)
    author = relationship("Author")
    parent_id = Column(Integer, ForeignKey("project_comments.id", ondelete="CASCADE"), index=True)
    version = Column(Integer)
    body = Column(String(2000), nullable=False)
    hidden = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class CollectionAccess(Base):
    __tablename__ = "collection_access"
    collection_id = Column(BigInteger, ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    public = Column(Boolean, nullable=False, default=False)


class CollectionProject(Base):
    __tablename__ = "collection_projects"
    collection_id = Column(BigInteger, ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)


class InboxSettings(Base):
    __tablename__ = "inbox_settings"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    releases = Column(Boolean, nullable=False)
    discussion = Column(Boolean, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    comment_id = Column(Integer, ForeignKey("project_comments.id", ondelete="CASCADE"))
    version = Column(Integer)
    seen = Column(Boolean, nullable=False, default=False)


class PendingPurge(Base):
    __tablename__ = "pending_purges"
    key = Column(String(512), primary_key=True)


class RetiredSlug(Base):
    __tablename__ = "retired_slugs"
    kind = Column(String(16), primary_key=True)
    slug = Column(String(220), primary_key=True)
