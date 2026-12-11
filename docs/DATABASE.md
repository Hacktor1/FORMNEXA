# FORMNEXA — Database: current schema and proposed target model

**Status:** current = PHASE 1.8B (model file upload & storage API on top of PHASE 1.8A). Alembic revisions `0001_init`, `0002_auth`, `0003_sessions`, `0004_creators_projects`, `0005_project_assets`, `0006_project_catalog`, `0007_model_ownership_lifecycle` and `0008_model_files_storage`; `0004` adds the public creator link, `projects`, check constraints and `id_sequences`, `0005` adds `project_assets`, `0006` adds project category/license links, `0007` adds model ownership/lifecycle and `model_files` lifecycle metadata, and `0008` adds opaque `storage_key`, unique storage-key/one-current-primary indexes, the `quota_locks` table, a `model_files` sequence row and reversibility. The model-library seed remains 4 public models with no files; drafts are possible through the API but not seeded. Proposed = project-centric target model for the expanded vision; roles, collaborators, versions/assets/components/BOM and production specifications remain proposed.

**Legend:** **Implemented** = current code/migration. **Proposed** = design concept for the future. **Vision** = long-term aspiration.

---

## 1. Current schema (implemented)

### 1.1 Tables

#### `authors`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | BigInteger | Primary key. |
| `display_name` | String(120) | Not null, indexed. Seed natural key for author lookup. |
| `slug` | String(120) | Nullable, unique where set (`ix_authors_slug`), indexed. Public creator slug; `NULL` for legacy authors. |
| `website` | String(512) | Nullable; optional public website URL. |
| `user_id` | Integer | Nullable, unique index (`ix_authors_user_id`), indexed; FK `users.id` `ON DELETE CASCADE`. Links one account to at most one creator profile; `NULL` for legacy authors. |
| `profile_image` | String(512) | Nullable; public-facing URL only. |
| `description` | Text | Nullable. |
| `created_at` | DateTime(timezone=True) | Nullable; Python default. |
| `updated_at` | DateTime(timezone=True) | Nullable; Python default/onupdate. |

There are no credentials, email, account or session fields. `authors` is the public-facing creator identity; `user_id` links it to a private `users` account, while legacy authors with `NULL` remain seed labels. The public DTO never exposes `user_id`.

#### `categories`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | BigInteger | Primary key. |
| `name` | String(120) | Not null, indexed. |
| `slug` | String(120) | Not null, unique via `ix_categories_slug`, indexed. |
| `parent_id` | BigInteger | Nullable; FK `categories.id` with `ON DELETE SET NULL`; self-referential. |
| `created_at` | DateTime(timezone=True) | Nullable; Python default. |
| `updated_at` | DateTime(timezone=True) | Nullable; Python default/onupdate. |

Supports a hierarchy, but the seed only uses top-level categories.

#### `licenses`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | BigInteger | Primary key. |
| `name` | String(120) | Not null. |
| `commercial_use` | Boolean | Not null; default false. |
| `modification_allowed` | Boolean | Not null; default false. |
| `attribution_required` | Boolean | Not null; default true. |
| `source_url` | String(512) | Nullable. |
| `created_at` | DateTime(timezone=True) | Nullable; Python default. |
| `updated_at` | DateTime(timezone=True) | Nullable; Python default/onupdate. |

No code/SPDX-style identifier, share-alike scope, compatibility metadata or marketplace terms.

#### `models`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | BigInteger | Primary key. |
| `slug` | String(220) | Not null, unique index. |
| `title` | String(220) | Not null. |
| `description` | Text | Nullable. |
| `category_id` | BigInteger | Nullable; FK `categories.id` with `ON DELETE SET NULL`; indexed. |
| `author_id` | BigInteger | Nullable; FK `authors.id` with `ON DELETE SET NULL`; indexed. |
| `license_id` | BigInteger | Nullable; FK `licenses.id` with `ON DELETE SET NULL`; indexed. |
| `owner_user_id` | Integer | Nullable; FK `users.id` with `ON DELETE CASCADE`; indexed. Added by `0007`; NULL for legacy/curated models. |
| `status` | String(20) | Not null; database default `draft` (legacy rows backfilled `published`); check `IN ('draft','published')`; indexed. Added by `0007`. |
| `visibility` | String(20) | Not null; database default `private` (legacy rows backfilled `public`); check `IN ('private','public','unlisted')`; indexed. Added by `0007`. |
| `thumbnail` | String(512) | Nullable; public-facing reference only. |
| `preview_file` | String(512) | Nullable; seed sets a preview path, but there is no file-serving route. |
| `created_at` | DateTime(timezone=True) | Nullable; Python default. |
| `updated_at` | DateTime(timezone=True) | Nullable; Python default/onupdate. |

One row = one catalog item. Public seed rows are published/public with NULL ownership; creator rows are draft/private until published. There is no asset type, asset purpose, version, project grouping or optional-section concept on `models`; file lifecycle lives on `model_files`.

#### `model_files`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | BigInteger | Primary key. |
| `model_id` | BigInteger | Not null; FK `models.id` with `ON DELETE CASCADE`; indexed. |
| `filename` | String(255) | Not null; public filename only. |
| `format` | String(20) | Not null; `glb`, `gltf`, `stl`, `3mf`, `obj`, `step` per the ORM comment. |
| `size` | BigInteger | Not null. |
| `storage_path` | String(512) | Nullable; legacy internal path, not serialized by the API. |
| `checksum` | String(128) | Not null; SHA-256 per the ORM comment. |
| `mime_type` | String(127) | Nullable; validated MIME for 1.8B uploads. Added by `0007`; NULL until a file row is created. |
| `purpose` | String(32) | Nullable; check `IN ('preview','primary','source','thumbnail')`. Added by `0007`; NULL for legacy rows. |
| `is_current` | Boolean | Not null; default `false`; check `(NOT is_current) OR superseded_at IS NULL`. Added by `0007`; existing files backfilled current. |
| `superseded_at` | DateTime(timezone=True) | Nullable; set when a newer file replaces this one. Added by `0007`; NULL for legacy rows. |
| `storage_key` | String(512) | Nullable; opaque storage key, unique where non-null. Added by `0008_model_files_storage`; populated for 1.8B uploads. |
| `created_at` | DateTime(timezone=True) | Nullable; Python default. |

Empty in the seed. `0007` adds MIME/purpose/current/superseded metadata; `0008_model_files_storage` adds `storage_key`, unique storage-key/one-current-primary indexes, the `quota_locks` table (`user_id` primary key, `updated_at` timestamp default `CURRENT_TIMESTAMP`, foreign key to `users.id` on delete cascade), a `model_files` sequence row and keeps the schema reversible. The 1.8B owner API writes these rows after bounded streaming and content validation; `storage_path`/`storage_key` are never serialized by the API. There is still no scan status, asset type registry, versioning or type-specific schema.

#### `collections`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | BigInteger | Primary key. |
| `title` | String(220) | Not null. |
| `description` | Text | Nullable. |
| `thumbnail` | String(512) | Nullable. |
| `created_at` | DateTime(timezone=True) | Nullable; Python default. |
| `updated_at` | DateTime(timezone=True) | Nullable; Python default/onupdate. |

Empty in the seed. No owner/creator, visibility, item ordering beyond the join table, or API/UI. It is a model-only collection table.

#### `projects`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | BigInteger | Primary key; assigned from the `projects` sequence (`id_sequences`), not an auto-increment. |
| `title` | String(220) | Not null; check `length(title) > 0`. |
| `slug` | String(220) | Not null, unique (`ix_projects_slug`), indexed. |
| `summary` | Text | Nullable. |
| `description` | Text | Nullable. |
| `owner_user_id` | Integer | Not null; FK `users.id` `ON DELETE CASCADE`; indexed. Private account owner. |
| `creator_author_id` | BigInteger | Not null; FK `authors.id` `ON DELETE RESTRICT`; indexed. Public creator. |
| `category_id` | BigInteger | Nullable; FK `categories.id` `ON DELETE SET NULL`; indexed. Added by `0006_project_catalog`; nullable until a creator assigns a catalog category. |
| `license_id` | BigInteger | Nullable; FK `licenses.id` `ON DELETE SET NULL`; indexed. Added by `0006_project_catalog`; nullable until a creator assigns a catalog license. |
| `status` | String(20) | Not null, default `'draft'`; check `IN ('draft','published')`; indexed. |
| `visibility` | String(20) | Not null, default `'private'`; check `IN ('private','unlisted','public')`; indexed. |
| `upstream_project_id` | BigInteger | Nullable; self-FK `projects.id` `ON DELETE RESTRICT`; indexed. Reserved for future forks/lineage; no fork writes yet. |
| `created_at` | DateTime(timezone=True) | Nullable; Python default. |
| `updated_at` | DateTime(timezone=True) | Nullable; Python default/onupdate. |

`ix_projects_status_visibility` supports the public predicate. A new project is `draft`/`private` by default; the API rejects `visibility` in the create body and requires explicit publish/unpublish endpoints. Deleting an owner cascades projects; deleting a creator blocks deletion while projects reference it (`RESTRICT`). `upstream_project_id` keeps a project from being deleted once it is an upstream.

#### `project_assets`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | BigInteger | Primary key; assigned from the `project_assets` sequence (`id_sequences`). |
| `project_id` | BigInteger | Not null; FK `projects.id` `ON DELETE CASCADE`; indexed. |
| `original_filename` | String(255) | Not null; check non-blank. |
| `storage_key` | String(512) | Not null; unique index. Random two-level key; never exposed through the API. |
| `asset_type` | String(40) | Not null; check `IN ('3d_model','image')`. |
| `format` | String(20) | Not null; check `IN ('stl','3mf','glb','jpg','png','webp')`. |
| `mime_type` | String(127) | Not null; detected/validated MIME, not a client-supplied header. |
| `size_bytes` | BigInteger | Not null; check `> 0`. |
| `sha256` | String(64) | Not null; check length 64; lowercase hex digest of the stored bytes. |
| `display_name` | String(220) | Nullable; owner-editable label. |
| `description` | Text | Nullable; owner-editable text. |
| `sort_order` | Integer | Not null; default 0; ordering with `id` for determinism. |
| `created_at` | DateTime(timezone=True) | Nullable; Python default. |
| `updated_at` | DateTime(timezone=True) | Nullable; Python default/onupdate. |

`ix_project_assets_project_sort` covers `(project_id, sort_order, id)`. The table stores metadata only; bytes live in the configured asset storage root outside PostgreSQL and outside the web root. Deleting a project cascades its assets; deleting an asset removes its blob after the DB transaction commits (best-effort; an orphan is never served). `0005_project_assets` inserts the sequence row and supports downgrade.

#### `collection_models`

| Column | Type | Constraints / notes |
|---|---|---|
| `collection_id` | BigInteger | Primary key (composite); FK `collections.id` with `ON DELETE CASCADE`. |
| `model_id` | BigInteger | Primary key (composite); FK `models.id` with `ON DELETE CASCADE`. |
| `position` | Integer | Not null; default 0.

Empty in the seed. Many-to-many between collections and models.

#### `id_sequences`

| Column | Type | Constraints / notes |
|---|---|---|
| `name` | VARCHAR(64) | Primary key; logical identity (`authors`, `projects`, `project_assets`, `models`). |
| `value` | BIGINT | Not null; next explicit id for that entity. |

Created by `0004_creators_projects` and seeded with the current max ids (`authors` starts at 5; `projects` starts at 0). `0005_project_assets` adds `project_assets=0`; `0007_model_ownership_lifecycle` adds `models=4`; `0008_model_files_storage` seeds the `model_files` sequence from existing rows. The service allocates `max(value) + 1` and commits it with the insert, so SQLite and PostgreSQL share one allocation strategy without an auto-increment BIGINT. Legacy authors keep ids 1–5.

### 1.2 Relationships (current)

- **Author — Model:** one-to-many (`models.author_id` → `authors.id`).
- **User — Author:** one-to-one nullable (`authors.user_id` → `users.id`); legacy authors have `NULL`.
- **Author — Project:** one-to-many (`projects.creator_author_id` → `authors.id`, `ON DELETE RESTRICT`).
- **User — Project:** one-to-many (`projects.owner_user_id` → `users.id`, `ON DELETE CASCADE`).
- **Project — Project:** nullable self-reference (`projects.upstream_project_id` → `projects.id`, `ON DELETE RESTRICT`) reserved for future forks.
- **Project — ProjectAsset:** one-to-many (`project_assets.project_id` → `projects.id`, `ON DELETE CASCADE`). Metadata only; bytes are in storage.
- **Category — Model:** one-to-many (`models.category_id` → `categories.id`).
- **License — Model:** one-to-many (`models.license_id` → `licenses.id`).
- **Model — ModelFile:** one-to-many (`model_files.model_id` → `models.id`, `ON DELETE CASCADE`).
- **Collection — Model:** many-to-many (`collection_models` join table, `ON DELETE CASCADE` on both sides).
- **Category — Category:** self-referential (`parent_id` → `categories.id`, `ON DELETE SET NULL`).

All foreign keys are defined and enforced by the database (SQLite foreign keys are enabled for local runs; PostgreSQL enforces them natively). Seed data is validated by looking up each model’s category, author and license; a missing reference raises a `RuntimeError` instead of silently skipping the model.

### 1.3 Indexes (current)

| Table | Columns |
|---|---|
| `authors` | `display_name` (`ix_authors_display_name`), `slug` (`ix_authors_slug`, unique), `user_id` (`ix_authors_user_id`, unique), `website`. |
| `categories` | `id`, `name` (`ix_categories_name`), `slug` (`ix_categories_slug`, unique). |
| `licenses` | `id`. |
| `models` | `id`, `slug` (`ix_models_slug`, unique), `title` (`ix_models_title`), `owner_user_id`, `status`, `visibility`, `category_id`, `author_id`, `license_id`; plus `ix_models_owner_user_id`, `ix_models_status_visibility`. |
| `model_files` | `id`, `model_id`, `checksum`, `format`, `mime_type`, `purpose`, `is_current`, `superseded_at`; plus `ix_model_files_purpose`, unique `uq_model_files_storage_key` (`storage_key`), and unique `uq_model_files_one_current_primary` (`model_id`) where `purpose='primary' AND is_current`. |
| `projects` | `id`, `slug` (`ix_projects_slug`, unique), `owner_user_id`, `creator_author_id`, `upstream_project_id`, `status`, `visibility`, plus `ix_projects_status_visibility` (`status`, `visibility`). |
| `project_assets` | `id`, `project_id`, `storage_key` (unique), `asset_type`, `format`, `sha256`, plus `ix_project_assets_project_sort` (`project_id`, `sort_order`, `id`). |
| `collections` | `id`, `title` (`ix_collections_title`). |
| `collection_models` | `collection_id`, `model_id` (composite primary key), plus `ix_collection_models_collection_id` and `ix_collection_models_model_id`. |
| `id_sequences` | `name` (primary key), `value`. |

### 1.4 Seed data

- **5 authors:** Formnex Labs, Community Contributor, Open Makers, Professional Studio, Proprietary. None has a `user_id` or slug in the seed.
- **6 categories:** Electronics, Mechanical Engineering, Workshop, Home & Living, Robotics, Tools.
- **5 licenses:** CC BY 4.0, CC BY-SA 4.0, CC BY-NC 4.0, CC0 1.0, Custom.
- **4 models:** `starter-robot-arm`, `desktop-calculator`, `smart-lock`, `modular-rack`.
- `model_files`, `collections`, `collection_models`, `project_assets`, `projects` and `users` are empty in the seed. The four model rows are published/public with NULL ownership; creator drafts are not seeded. `id_sequences` contains `authors=5`, `projects=0`, `project_assets=0` and `models=4`.

The migration uses explicit IDs and checks natural keys before inserting seed rows; a model with an unresolved category/author/license raises a `RuntimeError` instead of silently skipping that model. It uses Python-generated timestamps (not SQL `now()`), which keeps SQLite and PostgreSQL compatible.

### 1.5 Migration

`app/db/alembic/versions/0001_init.py` — revision `0001_init`, no `down_revision`, creates the seven tables, indexes, constraints and the seed, with a `downgrade` that drops the tables in reverse dependency order.

`0002_auth` adds `users`, `auth_tokens` and the renamed `sessions`/`auth_audit_events`; `0003_sessions` exposes the public `sessions` table. `0004_creators_projects` adds the nullable `authors.slug`/`website`/`user_id` columns (unique indexes), the `projects` table with status/visibility/title checks and self-FK, and the `id_sequences` table with `authors=5`/`projects=0` rows. It is backward-compatible for existing legacy rows because every new column is nullable and every constraint only applies to populated rows.

`0005_project_assets` creates `project_assets` with the FK CASCADE, non-empty filename/size/64-char SHA-256 and allowed asset_type/format checks, the unique storage key, `ix_project_assets_project_sort` and the `project_assets=0` sequence row. Its downgrade drops the table and the sequence row.
`0006_project_catalog` adds nullable project category/license FKs and an `updated_at` index. `0007_model_ownership_lifecycle` adds nullable `models.owner_user_id` (FK users CASCADE), `models.status`/`visibility` with checks and indexes, `model_files.mime_type`/`purpose`/`is_current`/`superseded_at` with a purpose check and current/superseded consistency check, `ix_models_status_visibility`, `ix_models_owner_user_id`, `ix_model_files_purpose`, backfills all legacy models as published/public with NULL ownership and `model_files` current rows, and seeds `models=4`. It is additive and reversible; new rows default to draft/private after the backfill. The roundtrip test runs on SQLite and PostgreSQL.

Run with:

```bash
# local dev (SQLite), from apps/api
cd apps/api
DATABASE_URL=sqlite:///formnexa-dev.db uv run alembic upgrade head

# Docker/Postgres — normally the entrypoint runs it with RUN_MIGRATIONS=true
DATABASE_URL=postgresql+psycopg://formnexa:${POSTGRES_PASSWORD}@postgres:5432/formnexa \
  uv run alembic upgrade head

# from any working directory (Alembic paths are relative to alembic.ini)
alembic -c apps/api/alembic.ini upgrade head
```

The Docker image runs `alembic upgrade head` before uvicorn when `RUN_MIGRATIONS=true`; this is what makes a fresh PostgreSQL container serve `/api/models` instead of returning 500.

### 1.6 API/DB notes (current)

- `GET /api/models` returns `total` (number of matches) and `count` (rows in the page), plus `limit` and `offset`; `limit` is 1–500 (default 100) and `offset` is ≥ 0. Ordering is deterministic by model id ascending. Only `status = 'published'` and `visibility = 'public'` rows are returned; `unlisted` rows are excluded from listing/search but remain directly addressable by slug.
- `GET /api/models/{slug}` returns a published `public` or `unlisted` model with file metadata (`filename`, `format`, `size`, `created_at`); drafts/private and foreign models return 404. `model_files.storage_path` and `checksum` are internal and are not serialized, so no server path or checksum leaks through the API.
- Owner routes `GET/POST /api/models/me`, `GET/PATCH/DELETE /api/models/me/{slug}` and `POST /api/models/me/{slug}/publish|/unpublish` operate on `owner_user_id` from the session; new rows are draft/private and publish requires title/description plus a current primary 3D file (409 otherwise). Owner DTOs may include ownership/lifecycle fields; public DTOs do not include owner ids, storage paths or checksums.
- `models.preview_file` may point at a 3D asset, but there is no public file-serving route yet. `preview3d.url` is therefore `null` in the API and the UI shows a placeholder; no guessed URL is produced.
- `GET /api/projects/me/{slug}/assets` returns owner metadata; `POST` requires CSRF and validates content; `PATCH`/`DELETE` require owner. `GET /api/projects/{slug}/assets` and `GET /api/assets/{id}/download|preview` are public but re-check the project's current status/visibility and return 404 when delivery is not allowed. Responses never include `storage_key` or filesystem paths.
- Project asset bytes are not in PostgreSQL. `project_assets` stores metadata plus a random storage key; the file lives under `FORMNEXA_ASSET_STORAGE_ROOT` (default `storage/assets`, outside the web root). `FORMNEXA_ASSET_MAX_FILE_BYTES` (default 50 MiB) and `FORMNEXA_ASSET_MAX_ACCOUNT_BYTES` (default 1 GiB) enforce per-file and per-account limits. Owner deletes and project deletes clean up blobs after commit; failed uploads leave no row/blob.
- The catalog is migration `0001_init`; authentication adds `0002_auth`, session exposure adds `0003_sessions`, `0004_creators_projects` adds the creator link, `projects` and `id_sequences`, `0005_project_assets` adds `project_assets` and its sequence row, `0006_project_catalog` adds nullable project category/license FKs and an `updated_at` index, `0007_model_ownership_lifecycle` adds model ownership/lifecycle and `model_files` metadata, and `0008_model_files_storage` adds `storage_key`, unique indexes, `quota_locks` and the `model_files` sequence. Future changes should add additive migrations and be tested against both SQLite and PostgreSQL.
- `GET /api/projects` (public) applies `status = 'published'` plus `visibility IN ('public','unlisted')`; private/draft rows are excluded from listing. `GET /api/projects/{slug}` returns a published `public` or `unlisted` project (unlisted is deliberately direct-URL reachable) and returns 404 for private/draft. Owner routes such as `GET /api/projects/me/{slug}` return any project owned by the session user, including drafts/private. Owner filtering is by `owner_user_id` from the session, never a client id.
- `GET /api/models` (public) applies `status = 'published'` plus `visibility = 'public'`; unlisted models are excluded from listing/search but are direct-URL reachable. `GET /api/models/me` returns all models owned by the session user, including drafts/private; owner filtering is by `owner_user_id` from the session, never a client id, and foreign/nonexistent models return 404.

### 1.7 Authentication schema (implemented, migration `0002_auth`)

The auth foundation is deliberately separate from the catalog. It stores credentials, opaque sessions and single-use e-mail tokens. It has no roles, collaborators or team permissions; minimal creator/project ownership is implemented in section 1.9.

| Table | Key columns / constraints | Purpose |
|---|---|---|
| `users` | `id` (Integer PK), `email` String(320) unique index, `password_hash` String(255) (Argon2id), `display_name` String(120), `is_active` Boolean default true, `email_verified_at` nullable, `created_at`/`updated_at` nullable. Check constraints reject blank email/hash. | Account credentials only. `authors` remains a separate seed label. |
| `sessions` | `id` Integer PK, `user_id` Integer FK `users.id` `ON DELETE CASCADE`, `token_hash` String(128) unique index, `csrf_token` String(128), `ip_address` String(64), `user_agent` String(512), `created_at`, `last_seen_at`, `expires_at` not null, `revoked_at`, `revoked_reason` String(32). Indexes: `ix_sessions_user_id`, unique `ix_sessions_token_hash`, `ix_sessions_user_expires`. Check constraint rejects blank token hash. | Server-side session; only the SHA-256 hash of the opaque cookie token is stored. Created as `auth_sessions` by `0002_auth` and renamed to `sessions` by `0003_sessions`. |
| `auth_tokens` | `id` Integer PK, `user_id` Integer FK `users.id` `ON DELETE CASCADE`, `purpose` String(32) with check `('email_verification', 'password_reset')`, `token_hash` String(128) unique index, `created_at`, `expires_at` not null, `consumed_at` nullable. Indexes: `ix_auth_tokens_user_id`, unique `ix_auth_tokens_token_hash`, `ix_auth_tokens_user_purpose`. Check constraint rejects blank token hash. | Single-use verification/reset tokens; only hashes are stored. |
| `auth_audit_events` | `id` Integer PK, `user_id` Integer FK `users.id` `ON DELETE SET NULL` nullable, `event_type` String(60) not null with non-empty check, `ip_address` String(64), `user_agent` String(512), `details` Text not null default `'{}'`, `created_at` nullable. Indexes: `ix_auth_audit_events_user_id`, `ix_auth_audit_events_type_created`, `ix_auth_audit_events_created_at`. | Append-only authentication audit trail. The application only inserts. |

`down_revision` is `0001_init`; `upgrade()` creates the four tables in dependency order (`users` first) and `downgrade()` drops them in reverse order. Migration `0002_auth` is included in the test migration chain: a fresh SQLite/PostgreSQL database upgrades through both revisions, the auth tables are empty, and downgrade/base/upgrade is repeatable.

### 1.8 Current verification

- SQLite fresh upgrade: `authors` 5, `categories` 6, `licenses` 5, `models` 4, `model_files` 0, `collections` 0, `collection_models` 0, `projects` 0, `project_assets` 0, `users` 0, `id_sequences` 5 (`authors=5`, `projects=0`, `project_assets=0`, `models=4`, `model_files=0`).
- `downgrade` → 0 tables/data; re-`upgrade` → counts again; `0008` downgrade/re-upgrade is covered by the migration test on SQLite and PostgreSQL.
- PostgreSQL 17 migration test (`tests/test_migrations.py::test_fresh_postgres_migration`): **1 passed** with a fresh PostgreSQL database; the full suite (including model ownership and asset tests) also runs against PostgreSQL 17 locally and in CI.
- `/api/models` → 200 with the 4 public models; `/api/models?limit=2&offset=2` → `count=2`, `total=4`, slugs `smart-lock`, `modular-rack`; unknown slug → 404; `limit=0` → 422.
- Full backend suite: **214 passed, 1 skipped** (215 collected) on SQLite. The skipped test is the PostgreSQL marker; it passes separately with a real PostgreSQL database (full suite **215 passed**). Local PostgreSQL 17 full suite: **215 passed**. The 48 authentication/session tests, 27 creator/project tests, 16 asset tests, 17 model ownership tests, updated migration/asset tests and 5 dependency-pin regressions cover registration, login, independent sessions, revocation, CSRF, single-use tokens, expiry, reset revocation, production email startup, audit logging, Argon2 lockfile paths, creator/project ownership, cross-account 404s, draft/private isolation, unlisted direct access, publish/unpublish, slug uniqueness, catalog assignment/clearing, model draft lifecycle, cross-owner 404s, legacy immutability, public DTO isolation, upload validation, quotas, visibility and storage cleanup.
- Frontend: **88 passed** in 20 test files (vitest).
- Docker API image built and healthy against PostgreSQL 17; `/api/models` returned 4 public models and `/api/models/me` returned 401 anonymously.

### 1.9 PHASE 1.5.1 creator/project schema, PHASE 1.5.2 project assets, PHASE 1.8A model ownership/lifecycle and PHASE 1.8B model file upload/storage (implemented)

`0004_creators_projects` adds the nullable `authors.slug`/`website`/`user_id` columns (unique, nullable, FK `users.id` ON DELETE CASCADE); it creates `projects` with `owner_user_id` (FK users CASCADE), `creator_author_id` (FK authors RESTRICT), status/visibility/title checks and a nullable `upstream_project_id` self-FK (RESTRICT), plus `ix_projects_status_visibility`. It creates `id_sequences` and seeds `authors=5`, `projects=0`. `0004` is reversible: the downgrade drops `projects`/`id_sequences` and rebuilds `authors` with `batch_alter_table` so SQLite can drop the columns that participate in the authors FK.

`0006_project_catalog` adds nullable project category/license FKs and an `updated_at` index. `0007_model_ownership_lifecycle` adds nullable `models.owner_user_id` (FK users CASCADE), `models.status`/`visibility` with checks and indexes, `model_files.mime_type`/`purpose`/`is_current`/`superseded_at` with a purpose check and current/superseded consistency check, `ix_models_status_visibility`, `ix_models_owner_user_id`, `ix_model_files_purpose`, backfills all legacy models as published/public with NULL ownership and `model_files` current rows, and seeds `models=4`. `0008_model_files_storage` adds `model_files.storage_key` (String 512, nullable), `uq_model_files_storage_key` (unique), backfills the newest legacy current primary per model before `uq_model_files_one_current_primary` (unique partial where `purpose='primary' AND is_current`), creates `quota_locks` (`user_id` PK, `updated_at` not null, FK users CASCADE), seeds the `model_files` sequence, and drops all of these on downgrade. `0008` is the current head and is reversible. `0007` is the previous head; `0005_project_assets` remains the last migration that creates `project_assets`.

The schema deliberately reserves fork lineage through `upstream_project_id` but exposes no fork endpoint, attribution logic or child-project creation. There is no `creators` table: the public identity is `authors` extended with the account link, which preserves legacy authors and existing `models.author_id` references. `projects.owner_user_id` is the private owner; `creator_author_id` is the public profile. Public DTOs do not select `users.email`, `users.password_hash` or session fields.

PHASE 1.5.2 adds the owner asset API (`/projects/me/{slug}/assets` list/PATCH/DELETE and `POST` upload) plus public delivery (`/projects/{slug}/assets`, `/assets/{id}/download|preview`) with server-side ownership, CSRF, format/magic-byte validation, quotas and project status/visibility re-checks. It also adds the workspace asset manager and public asset gallery in the frontend.

PHASE 1.8A adds owner-scoped model routes (`/models/me` and `/models/me/{slug}`) with session-derived ownership, default draft/private state, explicit publish/unpublish and 404 isolation for foreign/draft models. Public listing/search remains published/public only; public detail allows published public/unlisted. Publishing requires title/description and a current primary 3D file and returns 409 otherwise; there is no upload endpoint or fake primary file in this phase. `model_files` gains MIME/purpose/current/superseded metadata but remains empty in the seed until PHASE 1.8B uploads.

PHASE 1.8B adds the owner upload/list/delete API (`/models/me/{slug}/files`), `POST` with a `purpose` (`primary`, `source`, `preview`), content-derived MIME/format, opaque server-side storage keys, SHA-256/size, bounded streaming and per-file/account quotas, a partial unique index for one current primary, primary replacement with the old row marked superseded, deletion that demotes the model to draft/private when the last current primary is removed, and public owner delivery (`/models/{slug}/files/{id}/download|preview`) that re-checks model status/visibility and returns 404 for foreign/draft/private access. Public DTOs expose only filename/format/size/MIME/purpose/current/download/preview metadata. `model_files` is still empty in the seed; owner uploads populate it through this API.

---

## 2. What the current schema cannot represent

The current schema is a good model catalog, but it cannot represent the expanded vision:

- **One project with multiple asset types.** `project_assets` allows multiple files per project, but it is a flat metadata/file table with no asset type registry, grouping, versions, per-file purpose or type-specific metadata; a PCB, firmware, BOM and guide cannot yet be represented as distinct typed assets.
- **Project versions/release snapshots.** There is no version, release date, changelog, parent version or immutable manifest.
- **Typed assets and asset files.** There is basic `asset_type`/`format` on each project asset, and `model_files` has basic MIME/purpose/current-state metadata plus 1.8B storage keys/checksums, but there is no asset type registry, per-file purpose for project assets beyond `3d_model`/`image`, scan status, JSON metadata or type-specific schema. `model_files` remains a flat file list for catalog models.
- **Components/BOM.** There is no component catalog, project component link, quantity, role or substitute concept. A BOM can only be a file, if it existed at all.
- **Build guides/steps.** There is no guide, step, tool/time/skill/safety metadata or version linkage.
- **Discussions.** There is no comment/question/answer/thread/moderation model.
- **Production specifications.** There is no optional manufacturing data, process/material/quantity/compliance model, kept separate from the core library.
- **Creator accounts/ownership.** `authors` now has nullable `slug`, `website` and unique nullable `user_id` (section 1.1), so an account can own at most one public creator profile. `projects` has an owner account, a creator profile, status/visibility and a reserved upstream link. The `users` table remains credentials/sessions only; it has no roles, collaborators or team permissions. Roles and full permission systems remain proposed.
- **Per-asset licensing and remix lineage.** `licenses` has basic flags only; there is no per-asset override, compatibility metadata, parent/child project or attribution chain.
- **Tags.** Only hierarchical categories exist; there is no tag taxonomy.
- **Owned, visible collections.** `collections` has no owner/visibility and is not exposed by the API/UI. It is not yet the target “collection of projects” entity.
- **Localization/content translation.** There are no locale fields, message catalogs or content-translation structures.
- **File serving/signing.** Project assets have a safe public/owner download-preview route that re-checks project status/visibility, and catalog model files now have owner upload plus owner/published public download-preview routes that re-check model status/visibility; private/draft files are never exposed through a static directory. Signed URLs/S3 and dedicated access-control models remain future; `preview3d.url` is populated for published models with a current GLB primary.

This is the gap the target model in section 3 is designed to close — incrementally, without pretending the current tables are already that model.

---

## 3. Proposed target model (not implemented)

> **Status note:** the `project_assets` entity in section 3.2 has a limited implemented form (section 1.1/1.9): metadata-only rows with `original_filename`, `storage_key`, `asset_type`, `format`, `mime_type`, `size_bytes`, `sha256`, `display_name`, `description`, `sort_order` and timestamps. The proposed columns below (`asset_type_id`, `license_id`, `metadata`, `current_version_id`, `status`) and `asset_types`/`asset_files` are not implemented. The auth tables in section 1.7 are implemented and intentionally outside this project-centric proposal. `licenses` is an extension of an existing table and `categories` is an extension of an existing table; every other proposed entity is absent. The column lists are illustrative design proposals, not a migration or DDL. Final constraints, indexes and compatibility rules are open questions. Nothing else here should be implemented until the roadmap stage that requires it is underway.

### 3.1 Core project entities

#### `creators`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `handle` / `username` | Unique public handle (where used). |
| `display_name` | Not null. |
| `kind` | Person or organization (proposed). |
| `bio`, `avatar_url`, `website_url` | Optional profile fields. |
| `location` | Optional; for discovery/shipping later, not required. |
| `verified_at` | Optional verification state. |
| `account_id` | Nullable link to an identity/account record (future auth). |
| `created_at`, `updated_at` | Timestamps. |

A creator is a public identity, not necessarily an auth table. An organization can be a creator; an account can be an editor/owner. The current `authors` seed rows are a precursor, not the target.

#### `projects`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `slug` | Unique public slug. |
| `title`, `summary`, `description` | Core content; localizable content is a separate concern (see 3.5). |
| `status` | `draft`, `in_review`, `published`, `archived`, `rejected` (proposed). |
| `visibility` | `private`, `unlisted`, `public` (proposed). |
| `creator_id` | Not null (owner/creator). |
| `category_id` | Nullable primary category; categories can be hierarchical. |
| `default_license_id` | Nullable at the database level; publishing should require a license. |
| `cover_asset_id` | Nullable; a media asset used as the cover. |
| `difficulty`, `estimated_time` | Optional; useful for Learn/Explore, not required. |
| `language` | Content language (optional; separate from UI locale). |
| `created_at`, `updated_at`, `published_at`, `archived_at` | Timestamps. |

A project must have a creator and a title; it is valid with one 3D asset. PCB, firmware, BOM, guide and production fields are optional. The “sections” are capabilities, not mandatory columns.

#### `project_versions`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `project_id` | Not null; FK to `projects`. |
| `version_number` / `label` | e.g. `1.0`, `1.2`, `rev-b`; unique per project. |
| `status` | `draft`, `released`, `deprecated`, `archived` (proposed). |
| `changelog` / `release_notes` | What changed. |
| `released_at` | Nullable until release. |
| `parent_version_id` | Nullable; revision chain. |
| `created_at`, `updated_at` | Timestamps. |

A released version is an immutable snapshot concept. The project continues to evolve; old versions remain inspectable. The exact asset-manifest storage (join table `project_version_assets` versus nullable version links on assets) is an implementation choice; the contract is that a release points to a consistent set of assets and file checksums.

#### `project_assets`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `project_id` | Not null; FK to `projects`. |
| `asset_type_id` | Not null; FK to `asset_types`. |
| `title`, `description` | Optional human context. |
| `role` / `display_order` | Optional: primary, enclosure, firmware, datasheet, etc.; ordering for display. |
| `license_id` | Nullable; project default applies if null. |
| `uploader_id` / `creator_id` | Who added/maintained the asset; may differ from the project creator. |
| `metadata` | Optional JSON for type-specific data (units, material, board revision, firmware target, etc.), validated against the asset type schema. |
| `current_version_id` | Nullable; the released version this asset is associated with (implementation choice). |
| `status` | Draft/active/archived (proposed). |
| `created_at`, `updated_at` | Timestamps. |

This is the key extension from `models`: many typed assets per project, each with its own files and optional license. A 3D-only project has one `project_assets` row of type `3d_model`; a full project has many.

**Implemented limited form (PHASE 1.5.2):** `ProjectAsset` is metadata-only and attaches one validated file per row to a project. It has `original_filename`, random `storage_key`, `asset_type` (`3d_model`/`image`), canonical `format`, validated `mime_type`, `size_bytes`, `sha256`, `display_name`, `description`, `sort_order` and timestamps. It has no `asset_type_id`, per-file purpose/scan status, JSON metadata, license override, version link or status; a project can have multiple assets, but each row is one file.

#### `asset_types`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `code` | Unique machine code, e.g. `3d_model`, `cad`, `pcb`, `schematic`, `firmware`, `source_code`, `document`, `datasheet`, `bom`, `build_guide`, `image`, `video`. |
| `display_name` / localized labels | UI labels. |
| `accepted_mime` / `extensions` | Accepted file types. |
| `required_metadata` / `optional_metadata` | Schema references or definitions. |
| `previewable`, `printable`, `manufacturable`, `executable` | Capability flags. |
| `enabled` | Whether the type is available. |

The registry is the extension point. Adding a type should not require a new `projects` table or a new top-level service.

#### `asset_files`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `asset_id` | Not null; FK to `project_assets`, cascade. |
| `purpose` | `primary`, `preview`, `source`, `build`, `datasheet`, `documentation`, etc. |
| `filename`, `mime_type` | Public filename/MIME (validated). |
| `size` | Byte size. |
| `checksum_sha256` | Integrity; internal, not publicly exposed. |
| `storage_key` | Internal object-storage key; never exposed. |
| `scan_status` | Pending/clean/quarantined/etc. (proposed). |
| `visibility` | Public/private/unlisted as appropriate. |
| `created_at` | Timestamp. |

Multiple files per asset are normal (STL + 3MF + preview; schematic + layout + Gerbers). The database stores metadata and a storage key; the object store holds the bytes. No server path is serialized.

### 3.2 Components and BOM

#### `components`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `name`, `manufacturer`, `part_number` | Identification; a unique constraint on manufacturer + part number is proposed where data allows. |
| `description`, `category` | Catalog context. |
| `datasheet_url` | Optional link; datasheets may also be assets. |
| `specs` | Optional JSON for electrical/mechanical specs. |
| `lifecycle_status` | Active/obsolete/NRND/etc. (proposed). |
| `created_at`, `updated_at` | Timestamps. |

A component is a catalog entry. A project’s choice of that component is a separate link with quantity/role/notes, so the catalog is not mutated by a build.

#### `project_components`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `project_id` / `version_id` | Link to the project and, where relevant, a specific version. |
| `component_id` | Not null; FK to `components`. |
| `role` | e.g. main controller, connector, fastener, power element. |
| `quantity`, `unit` | How many/which unit in the build. |
| `notes` | Integration/placement notes. |
| `required_for_build` | Whether the build needs it. |
| `substitutes` | Optional JSON/list of alternative components. |
| `created_at`, `updated_at` | Timestamps. |

This is the structured BOM link. A source BOM file can also exist as an asset for exact vendor format, but the structured link enables queries, consistency checks and display. The BOM is tied to a PCB/assembly revision; changing a part creates a new revision/version or an explicit change record.

### 3.3 Learning and community

#### `build_guides`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `project_id` / `version_id` | Link to the project and the version the guide applies to. |
| `title`, `estimated_time`, `skill_level`, `tools`, `safety_notes` | Guide metadata. |
| `status` | Draft/published/archived (proposed). |
| `created_at`, `updated_at` | Timestamps. |

A guide is versioned content, not a permanent global page. The same project can have different guides for different revisions; Learn can surface the guide for the version the user is viewing.

#### `build_steps`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `guide_id` | Not null; FK to `build_guides`, cascade. |
| `step_number` | Ordering; unique per guide (proposed). |
| `title`, `body` | Step content (rich text/Markdown). |
| `media_asset_id` | Optional image/video/diagram asset. |
| `notes`, `warnings` | Optional safety/tooling notes. |
| `created_at`, `updated_at` | Timestamps. |

Steps can reference components/parts in prose or via optional link tables; a minimal design keeps the reference in the step body/metadata and adds structured links only if needed.

#### `discussions`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `project_id` / `version_id` | Link to the project/version (version optional). |
| `author_id` | Not null; creator/account identity. |
| `parent_id` | Nullable; threaded replies. |
| `body` | Message/content. |
| `kind` | Comment, question, answer, feedback/review (proposed). |
| `status` | Public/archived/moderated (proposed). |
| `created_at`, `updated_at` | Timestamps. |

Comments, Q&A and feedback can share this model with a `kind`; a separate Q&A table is not necessary at first. Moderation/reporting fields are an operational extension.

### 3.4 Rights and production

#### `licenses` (extended; current table exists)

The current `licenses` table has `name`, `commercial_use`, `modification_allowed`, `attribution_required` and `source_url`. The target can extend it (or add a license-detail/definition table) with:

- a stable `code` (e.g. `cc-by-4.0`) and localized names;
- share-alike flag/scope;
- commercial-use and modification semantics beyond booleans where needed;
- attribution requirements and recommended credit text;
- compatibility metadata for remixes/marketplace;
- source URL and version.

Existing seed licenses can be mapped; the current table should not be dropped or repurposed without a migration/contract plan. Per-project and per-asset overrides need a clear precedence rule (asset override vs project default vs platform terms).

#### `production_specifications`

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `project_id` / `version_id` | Link to the project/version; optional at the project level. |
| `process` | 3D printing, PCB fabrication/assembly, laser, CNC, electronics assembly, etc. |
| `material`, `quantities`, `tolerances`, `finish` | Manufacturing requirements (as relevant). |
| `file_requirements` | Required files/format/checksums. |
| `compliance` / `quality_notes` | Standards, testing, safety notes. |
| `partner_constraints` | Optional partner/process constraints. |
| `status`, `created_at`, `updated_at` | Lifecycle. |

This is deliberately separate from the core library. A project can be complete without a production specification. Manufacturing integrations, quotes and fulfillment are later Stage 6 concerns and must not become core columns or required fields.

#### `project_lineage` (remix/derivative)

| Proposed column | Notes |
|---|---|
| `id` | Primary key. |
| `child_project_id` / `child_version_id` | The derivative. |
| `parent_project_id` / `parent_version_id` | The original (optional level). |
| `parent_asset_id` | Optional if the derivative is based on one asset. |
| `relation` | Remix, fork, translation, adaptation, etc. |
| `license_compatibility` | Computed/stored check or reference. |
| `created_at` | Timestamp. |

This makes remixes and attribution explicit rather than a text note. License compatibility rules are a legal/product decision; the data model should support the relationship, not encode a complete legal interpretation.

### 3.5 Discovery and localization

#### `categories` / `tags`

The current `categories` table can be extended (or a new tag table added) with:

- `categories`: `id`, `name`, `slug` (unique), `parent_id`, `description`, `sort_order`, timestamps; keep hierarchy.
- `tags`: `id`, `name`, `slug` (unique), timestamps; `project_tags` / `asset_tags` join tables for M:N use.

Tags are useful for facets that do not fit a hierarchy (material, difficulty, technology, use case). They should be normalized, curated and searchable, not free-form chaos.

#### `collections` / `bookmarks` (target)

The current `collections` table is model-only and has no owner/visibility. The target can be split/extended into:

- `collections`: `id`, `owner_id`/`creator_id`, `title`, `description`, `visibility`, `cover_asset_id`, timestamps.
- `collection_items`: `collection_id`, `project_id`, `position`, timestamps; cascade on delete.
- `bookmarks` (if personal bookmarks are distinct from curated collections): `owner_id`, `project_id`, `created_at`, with a unique constraint.

This is a future model; the existing table should not be assumed to satisfy it without a migration.

#### Localization / content translation

- **UI language:** message catalogs keyed by string/ID, with locale routing; not a database table necessarily.
- **Content language:** project/asset metadata can carry a language and optional translations. A translation table or localized-field structure is needed only if the product requires editable translations of public content.
- UI locale and content language are separate. A Czech user can read an English project; a project can be authored in Czech and displayed in Czech with an English UI.

This is proposed; the current build has neither.

---

## 4. Relationships and worked examples (proposed)

```text
creators ||--o{ projects
projects ||--o{ project_versions
projects ||--o{ project_assets
project_assets ||--o{ asset_files
project_assets }o--|| asset_types
projects ||--o{ project_components
components ||--o{ project_components
projects ||--o{ build_guides
build_guides ||--o{ build_steps
projects ||--o{ discussions
projects }o--|| licenses (default)
project_assets }o--o| licenses (optional override)
projects ||--o{ production_specifications (optional, future)
project_versions ||--o{ project_version_assets (manifest, proposed)
projects ||--o{ project_lineage (as child)
projects ||--o{ project_lineage (as parent)
collections ||--o{ collection_items }o--|| projects
```

**Minimal project:** one creator, one project, one released version (or draft + release), one `project_assets` row of type `3d_model`, one or two `asset_files` (STL/3MF), one default license, one category. No components, guides, discussions or production spec. This is complete.

**Smart lock project:** the project has a PCB asset (schematic/layout/Gerbers), a firmware asset (source/build/target/binary) linked to hardware revision B, an enclosure asset linked to the same mechanical interface, a BOM with `project_components` and a source file, datasheet assets linked to components, a build guide tied to version 1.2, media, and optionally a production spec. The viewer can navigate project → PCB → firmware/revision → BOM/components/datasheets → guide/version.

**Enclosure/PCB linkage:** both assets share the project/version. The enclosure has mechanical interface metadata; the PCB has a revision. A PCB revision change creates a new version or an explicit compatibility record; the platform can warn that the enclosure was validated for the old revision without claiming full CAD validation.

**Datasheet → component → BOM:** the component catalog entry has a datasheet asset; the project BOM links the chosen component; the project page can show datasheets for the parts in the build.

**Guide → version:** the guide is attached to a project/version. A new project version can have a new/updated guide; the old guide remains with the old version. Learn content links to the guide without detaching it from its build.

**Version compatibility:** firmware carries a hardware/PCB revision; the BOM/PCB carries a revision; the guide/production spec carry a project version. A “known-good bundle” is a curated released version whose assets are intended to work together. The platform can show compatibility metadata and warnings; it does not need full EDA/CAD validation at launch.

---

## 5. Constraints, indexes and integrity (proposed)

- **Uniqueness:** project slugs, asset type codes, category slugs, tag slugs, license codes, version numbers per project; manufacturer + part number for components where the data supports it.
- **Foreign keys:** enforce relationships; cascade for child files/steps/join rows; restrict/set-null for optional ownership/history where deleting a parent should not silently destroy audit/version data. Versioned content should generally be protected from cascading deletes.
- **Not-null:** essential identity fields (project title/slug/status/creator, asset type, file checksum/storage key, guide steps). Optional sections must remain nullable.
- **Check constraints:** status/visibility enums where practical; non-negative sizes/quantities; checksum format; URL schemes; no empty required titles. `0007` adds checks on `models.status`/`models.visibility` and `model_files.purpose`/current-state; `0008` adds the one-current-primary uniqueness constraint via a partial unique index (no new check constraint). The target should extend them if the upload phase adds scan/status or type-specific constraints.
- **Timestamps:** UTC, application-generated for portability; timezone-aware where the database supports it.
- **Indexes:** project slug/creator/status; asset project/type/version; version project/number; component manufacturer/part number; discussion project/created; collection item position; search/trigram/full-text as needed. Do not index every JSON field.
- **Content integrity:** checksums on files; scan status; version manifest snapshots; audit/change history for publish/moderation/permission changes.
- **Avoid EAV overuse:** use explicit columns for common, queried attributes and validated JSON for genuinely type-specific/optional data. A generic `attributes` table for everything makes integrity and UX harder.

---

## 6. Migration policy and verification

**Current:** revisions `0001_init`, `0002_auth`, `0003_sessions`, `0004_creators_projects`, `0005_project_assets`, `0006_project_catalog`, `0007_model_ownership_lifecycle` and `0008_model_files_storage`. `0008` is the head and is the current schema migration; it is additive and reversible. The schema is current as of PHASE 1.8B.

**Proposed future policy:**

- Additive migrations first; expand/contract for breaking changes.
- Test every migration on SQLite and PostgreSQL 17; include a fresh-upgrade and downgrade path where feasible.
- Back up before destructive changes; have a rollback/roll-forward plan.
- Keep the old API working during a transition where possible; add new tables/endpoints alongside, then deprecate.
- Seed/demo data is separate from user data; backfill must be idempotent and auditable.
- Documentation-only changes must not alter the schema; any future schema work must include its own migrations, constraints and tests on both databases.

**Current verification:**

- SQLite fresh upgrade: `authors` 5, `categories` 6, `licenses` 5, `models` 4, `model_files` 0, `collections` 0, `collection_models` 0, `users` 0, `projects` 0, `id_sequences` 5 (`authors=5`, `projects=0`, `project_assets=0`, `models=4`, `model_files=0`).
- `downgrade` → 0 tables/data; re-`upgrade` → counts again; `0008` downgrade/re-upgrade is covered by the migration test on SQLite and PostgreSQL.
- PostgreSQL 17 migration test: **1 passed** with a fresh database; local PostgreSQL 17 full suite: **215 passed**.
- API: `/api/models` returns 4 public models; pagination `limit=2&offset=2` returns `count=2`, `total=4`, slugs `smart-lock`, `modular-rack`; unknown slug → 404; `limit=0` → 422.
- Backend suite: **214 passed, 1 skipped** (215 collected) on SQLite; with `TEST_DATABASE_URL` set the PostgreSQL marker passes and the full suite is **215 passed**; the skipped test is the PostgreSQL marker only.
- Frontend: **88 passed** in 20 files.
- Docker API image built and healthy against PostgreSQL 17; `/api/models` returned 4 public models and `/api/models/me` returned 401 anonymously.

**Proposed entities:** no tests or migrations are added for section 3 because it does not exist. The `0004`, `0006`, `0007` and `0008` creator/project/catalog/storage schemas are implemented and are not part of the proposed target model; any future schema work must include its own migrations, constraints and tests on both databases.

---

## 7. Explicitly not implemented

- All entities, columns, relationships, indexes and constraints in section 3.
- Any migration, schema change, seed data or API/UI support for the target model.
- A working component/BOM, build-guide, discussion, production-specification, version or remix system.
- Roles/collaborators/teams, signed URLs/S3, thumbnail/3D conversion and malware scanning remain future; project/model file delivery itself is implemented for the allowed states.
- Any assumption that the current `models`/`model_files`/`collections`/`licenses` tables are already the target model. They are current entities with the same broad ideas but different granularity and relationships. A future migration must map them deliberately; the current data is seed/demo data (4 public models, no files/collections), although owner drafts and model files can exist through the API.