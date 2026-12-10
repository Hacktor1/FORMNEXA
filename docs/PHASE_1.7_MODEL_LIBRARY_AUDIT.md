# FORMNEXA — PHASE 1.7: Model Library Infrastructure Audit

**Repository:** `Hacktor1/FORMNEXA`  
**Starting HEAD:** `6e41278fab19bc84fbadbd499da67d9a57917667`  
**Date:** 2026-12-10  
**Status:** Audit and planning only. No application behavior was changed, no migration was applied, and no dependency was added.

This report answers one question: what is actually present in the model library today, what is missing, and what is the smallest technically sound path to real model uploads, secure delivery and working 3D previews without duplicating the existing project asset infrastructure.

The short answer: the catalog schema and read API exist, but the model library is **metadata-only**. There are four seed models, zero `model_files` rows, no owner/account link on models, no draft/published state, no upload endpoint, no file-serving route, no thumbnail handling beyond external URL metadata, and a `preview3d.url` that is intentionally `null`. The project asset pipeline from PHASE 1.5.2 is mature and should be reused for storage, validation, quotas, delivery and cleanup, but `ProjectAsset` must not be forced into the model library. A separate `Model`/`ModelFile` design with a small additive migration is the right shape.

---

## 1. Current architecture

### 1.1 Runtime and repository facts

- **Web:** Next.js 16.4.6 App Router, React 19.3.1, TypeScript 6.0.3, Tailwind CSS 4. Server components fetch the API; the 3D viewer is a client component.
- **API:** FastAPI 0.165.0, SQLAlchemy 2.1.9 synchronous engine, Alembic 1.20.1, Python 3.11, psycopg 3.3.9 / aiosqlite 0.22.0.
- **Database:** PostgreSQL 17 in Docker; SQLite locally. `DATABASE_URL` selects the backend.
- **Topology:** one API process (the Dockerfile currently runs one uvicorn worker) and the Next.js app. There is no queue, worker, CDN, object-store adapter or search service in the current build. Meilisearch settings exist in `config.py` but are not wired.
- **Storage:** project asset bytes live in a configurable local filesystem root outside the web root, default `storage/assets` (`FORMNEXA_ASSET_STORAGE_ROOT`). The Docker compose mounts a named volume at `/app/storage/assets`. Model files would use the same backend if the proposal is followed.
- **Public surface:** `GET /api/models`, `GET /api/models/{slug}`, plus the auth/creator/project routes. The catalog API is read-only today. There are no model upload, ownership, draft/publish or file-delivery endpoints.
- **Deployment:** the API image is non-root, runs migrations on boot when `RUN_MIGRATIONS=true`, and starts a single uvicorn worker. The web app is normally run separately. Production deployment and load testing were not performed.

Relevant files: `apps/api/app/api/models.py`, `apps/api/app/db/models.py`, `apps/api/app/db/alembic/versions/0001_init.py`, `apps/api/app/db/alembic/versions/0004_creators_projects.py`, `apps/api/app/services/asset_validation.py`, `apps/api/app/services/asset_service.py`, `apps/api/app/services/storage.py`, `apps/api/app/services/asset_delivery.py`, `apps/web/components/cards/model-card.tsx`, `apps/web/components/pages/model-detail-page.tsx`, `apps/web/components/viewers/model-3d-block.tsx`, `apps/web/components/viewers/model-3d-preview.tsx`, `apps/web/lib/api.ts`.

### 1.2 Current data model

The catalog has seven original tables plus `projects`, `project_assets`, and the authentication tables. The model-related facts are:

| Entity | Current role | Important columns / constraints | Current gap |
|---|---|---|---|
| `authors` | Public creator identity and model author | `id`, `display_name`, `profile_image`, `description`, timestamps; migration `0004` adds nullable unique `slug`, `website`, and unique nullable `user_id` | Legacy seed authors have `NULL` slug and `NULL` user_id, so they cannot be linked to an authenticated account or `/creator/[slug]` page |
| `categories` | Catalog categories | `id`, `name`, unique `slug`, optional `parent_id` | Complete enough for models |
| `licenses` | License flags/source URL | `id`, `name`, commercial/modification/attribution flags, `source_url` | Basic; no compatibility/remix model |
| `models` | One catalog row per model | `id`, unique `slug`, `title` (220), `description`, nullable `category_id`, nullable `author_id`, nullable `license_id`, `thumbnail` (512), `preview_file` (512), free-text `visibility` default `public`, timestamps | No `status`, no `owner_user_id`, no constraints on `visibility`, no primary-file pointer, no index on `updated_at`; `preview_file` is a denormalized legacy reference that the API does not use |
| `model_files` | Child rows for model files | `id`, `model_id` FK `ON DELETE CASCADE`, `filename` (255), free-text `format`, `size`, nullable `storage_path` (512), non-null `checksum` (128), `created_at` | No `mime_type`, no `purpose`, no `is_current`/`superseded_at`, no scan state, no positive-size/checksum-length constraints, no unique storage key, no `updated_at`; empty in seed; comment lists OBJ/STEP but nothing enforces or supports them |
| `collections` / `collection_models` | Model-only many-to-many collection | `collections` has no owner/visibility; join has `position` | Unowned, empty, no API/UI; out of scope for this phase |
| `projects` | Creator project aggregate | `owner_user_id`, `creator_author_id`, `status`/`visibility` checks, `upstream_project_id` reserved, timestamps | Different aggregate; not a model library substitute |
| `project_assets` | Metadata-only file attached to a project | `project_id`, random `storage_key` unique, `asset_type`, `format`, `mime_type`, `size_bytes`, `sha256`, display metadata, `sort_order`, timestamps | Reusable patterns; not appropriate as the model library entity |
| `users` / `sessions` / `auth_tokens` / `auth_audit_events` | Authentication and session state | Hashed passwords, opaque sessions, CSRF, single-use tokens, audit events | No content roles or collaborator model; one account may own at most one creator profile |

Seed state: 5 authors, 6 categories, 5 licenses, 4 models, 0 `model_files`, 0 `collections`, 0 `collection_models`, 0 projects, 0 project assets. `id_sequences` contains `authors=5`, `projects=0`, `project_assets=0`. The four seed models are:

- `starter-robot-arm` — Formnex Labs, Custom
- `desktop-calculator` — Open Makers, CC0 1.0
- `smart-lock` — Proprietary, Custom
- `modular-rack` — Formnex Labs, CC BY 4.0

The seed authors are the original five `authors` rows. They have display names but no public slug and no account link. Consequently, a model card can show “Formnex Labs” as text, but there is no public creator profile or creator page for that author. This is a real attribution gap, not just a UI detail.

### 1.3 Current model API

`apps/api/app/api/models.py` exposes two read-only endpoints:

| Endpoint | Behavior |
|---|---|
| `GET /api/models?q=&category=&limit=&offset=` | Filters `models.visibility == 'public'`; optional category slug and case-insensitive search over slug/title/description; `limit` 1–500 default 100; `offset` ≥ 0; returns `count`, `total`, `limit`, `offset`, `query`, `category`, `models`; orders by model id ascending; invalid limit/offset returns 422 |
| `GET /api/models/{slug}` | Public detail; joins category/author/license/files; returns metadata plus `files` and `preview3d`; 404 for missing or non-public |

The public model object includes: `id`, `slug`, `title`, `description`, `category` (slug or null), `author` (display name or null), `license` (summary or null), `thumbnail`, `preview_file`, and, for detail, `files`, `preview3d`, `created_at`, `updated_at`, `visibility`.

`files` items expose only `id`, `filename`, `format`, `size`, `created_at`. `storage_path` and `checksum` are intentionally not serialized. `preview3d` always contains `supported_formats: ["glb", "gltf"]`, `format` (the first GLB/GLTF file or null), and `url: null`. There is no fake file URL.

Important consequences:

- Because the API filters exactly `visibility == 'public'`, any model with another string value is invisible to public endpoints. There is no check constraint to prevent an invalid value, and no draft/unlisted state exists.
- `author` is a display-name string, not a slug or account link. The API does not expose `author_id`, so the frontend cannot build a reliable creator page link. Legacy authors have no slug anyway.
- The list endpoint does not return `created_at`, `updated_at` or `visibility`; only detail does. The frontend `ModelCardData` matches that narrower shape.
- The API is read-only. There is no authenticated upload path, no ownership check, no publish transition and no file download/preview route.

### 1.4 Current frontend

- `ModelCard` / `ModelMedia` render a thumbnail with `next/image` for HTTP URLs or a plain `<img>` for relative paths. If `thumbnail` is null, a neutral placeholder is shown. If the thumbnail URL is external and fails, there is no fallback to the placeholder; the image simply fails. The four seed thumbnails are external `https://cdn.formnexa.dev/thumbs/{slug}.jpg` references, not files stored or served by FORMNEXA.
- `ModelDetailPage` renders media, a click-to-open 3D block, title/description/category/author/license, metadata, a files table and license terms. The files table shows filename and size, plus a “3D” badge for GLB/GLTF, but it has **no download link and no preview link**. When `model.files` is empty it shows the empty state. When `preview3d.url` is null it shows a note that a preview is unavailable.
- `Model3DBlock` receives `url` and `format`; if `url` is null it renders a neutral “not available” placeholder. If a URL exists, it renders a client component behind an explicit “open” click. `Model3DPreview` dynamically imports `@google/model-viewer`, attaches `load`/`error` listeners in a layout effect, shows a loading overlay, an error state with retry, and uses `loading="lazy"`, camera controls and a fixed camera orbit. It does not show a poster unless one is supplied (the detail page does not pass one), does not show progress, and does not enforce that the URL is actually a GLB/GLTF; it trusts the API. The unit test covers only listener registration/cleanup, not the real web component.
- `ModelCardData` has `thumbnail` and `preview_file` but no `author_slug`, no file URLs and no status/visibility. `ModelFileData` has only id/filename/format/size/created_at. `Model3DPreview` has `supported_formats`, `format`, `url`.
- The workspace currently has project creation, project asset upload/delete and creator profile edit. There is no model creation, model upload, model draft list, model publish or model file manager.
- The Creator-profile guard for `/workspace/projects/new` and `/cs/workspace/projects/new` exists from PHASE 1.6 and redirects un-creator accounts to the localized `/creator/edit`. There is no equivalent model-creation guard because there is no model-creation route.

### 1.5 Storage, validation and project asset patterns

Project assets are the strongest existing pattern:

- `LocalAssetStorage` writes to a random two-level key (`xx/<32 hex><ext>`), uses a temporary file plus atomic rename and fsync, validates keys against a strict regex, and resolves paths inside the configured root.
- `create_asset` reads the uploaded bytes, enforces a non-empty check and a per-file limit, calls content-based validation, computes SHA-256, writes the blob, inserts metadata, commits, and deletes the blob if commit fails. Deletion deletes the row/commits and then best-effort deletes the blob; an orphan blob can remain but is never served through an asset ID.
- `asset_validation.py` allows `.stl`, `.3mf`, `.glb`, `.jpg/.jpeg`, `.png`, `.webp`. It validates content: binary/ASCII STL structure, 3MF ZIP required entries/path safety/200 MiB uncompressed limit without extraction, GLB header/chunks/JSON/`asset.version`/BIN chunk, PNG chunks/CRC/IEND, JPEG SOF/SOS/EOI, and WebP RIFF/VP8 chunks. It uses a safe basename helper and rejects traversal/control characters.
- Defaults: 50 MiB per project asset, 1 GiB per account across that project’s assets (`asset_max_file_bytes`, `asset_max_account_bytes`). Configuration is `FORMNEXA_ASSET_STORAGE_ROOT`, `FORMNEXA_ASSET_MAX_FILE_BYTES`, `FORMNEXA_ASSET_MAX_ACCOUNT_BYTES`.
- Public delivery is `/api/assets/{id}/download` and `/api/assets/{id}/preview`, gated by the linked project’s current `status='published'` and visibility `public`/`unlisted`; responses use `attachment` or `inline`, detected MIME, `no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` and `Cross-Origin-Resource-Policy: same-origin`.
- This pattern is reusable: storage interface, random keys, atomic writes, content validation, quota checks, ownership checks, re-check-on-delivery, cleanup and header hardening. It is not reusable as an entity model: `ProjectAsset` belongs to a `Project`, while a model is a standalone catalog item that may later be embedded in a project. Forcing one abstraction would couple the library to the project aggregate and complicate standalone publishing.
- Current limitations: no malware scanning, no thumbnails, no 3D conversion, no dimension/pixel caps on images, no external-URI rejection for glTF, no model-specific quotas, and the in-process rate limiter is used only for auth routes and assumes a single process/worker.

### 1.6 Implementation status matrix

| Area | Status | Evidence / note |
|---|---|---|
| `models` / `model_files` entities | Implemented as catalog metadata | Tables exist; seed has 4 models and 0 files |
| Model read API | Implemented | `GET /api/models`, `GET /api/models/{slug}`; public-only; file metadata only |
| Model ownership | Missing | No `owner_user_id`; `author_id` is nullable and not account-linked for legacy authors |
| Draft/published state | Missing | No `status`; all seed rows are public; no transitions |
| Model visibility model | Partial / broken for non-public | Free-text `visibility`, API only treats `public` as visible; no check constraint; no private/unlisted states |
| Model upload | Missing | No authenticated multipart endpoint, no ownership/quota path |
| File validation for models | Reusable, not wired | `asset_validation.py` works for project assets; no model route uses it |
| Storage for models | Reusable, not used | `LocalAssetStorage` exists; `model_files.storage_path` is unused/empty |
| Checksums | Schema field exists; no write path | `model_files.checksum` is non-null but nothing inserts a real checksum; project assets compute SHA-256 |
| Public download/preview | Missing for models | `preview3d.url` is always null; project asset delivery exists but is project-scoped |
| Thumbnails | Partial metadata only | `models.thumbnail` accepts a URL; no upload/validation/storage/generation; seed uses external CDN URLs |
| Real 3D preview | Viewer slot only | `Model3DBlock` works if a URL is supplied; no model file is ever exposed, so the slot is empty |
| File replacement/deletion | Missing for models | Project asset delete/replace patterns exist; model APIs do not |
| Quotas/abuse | Project quotas exist; model quotas missing | No model file/model/account limits; rate limiter is auth-only and process-local |
| Tests | Partial | Model tests cover list/detail/404/file metadata/no storage path; no upload/ownership/state/delivery/replacement tests |
| Docs | Mostly accurate; stale counts | `ARCHITECTURE.md`, `DATABASE.md`, `SECURITY.md` describe the metadata-only gap; ROADMAP frontend count is stale and will be corrected in this commit |

### 1.7 What is implemented, partial and missing

**Implemented**

- Catalog entities and read APIs for models, authors, categories and licenses.
- Seed data for four models and the reference catalog.
- Project asset upload/validation/storage/delivery and ownership patterns.
- Authentication, sessions, CSRF, creator profiles and owner-scoped project routes.
- A `model_files` schema with filename/format/size/internal storage path/checksum, and a `preview3d` DTO with a deliberately null URL.
- A `@google/model-viewer` client component with loading/error/retry states.

**Partially implemented**

- `models.visibility` exists as a string but has no constrained states; the API only exposes `public`.
- `model_files` exists structurally but is empty and lacks the metadata/constraints needed for a real file lifecycle.
- `models.thumbnail` and `preview_file` exist as public metadata strings, but no upload/storage/generation/use path exists.
- The 3D viewer is ready for a URL, but the API never supplies one and the UI has no download/fallback link for unsupported formats.

**Missing**

- Authenticated model creation and upload; creator/account ownership; draft/published/unlisted states; publish/unpublish; model deletion; file replacement; safe public download/preview; thumbnail upload/validation/storage; model quotas/rate limits; migration constraints/indexes; backend/frontend tests for the new flows; model file serving; real 3D delivery; creator links from models; legacy author attribution/backfill decision; collections ownership (out of scope).

### 1.8 Findings and risks in the current design

1. **Metadata-only catalog.** There is no path from a user upload to a `model_files` row, so the schema’s storage/checksum fields are currently declarative, not operational.
2. **No ownership.** `models.author_id` points to an `authors` row, not necessarily a `users` account. Seed authors have no slug/user_id. New models would need an explicit owner/creator rule; otherwise anyone could be attributed to any author, or legacy rows would remain unowned forever.
3. **No lifecycle.** There is no draft/published distinction, so there is no safe way to accept an upload before it is ready, no unlisted/direct-link state, and no way to unpublish without deleting. The API’s `visibility == 'public'` filter also makes an invalid value silently invisible.
4. **No delivery.** `preview3d.url` is null by design. Even if `model_files` rows exist, there is no route that checks model visibility and serves bytes. `model_files.storage_path` must never become a static URL.
5. **Seed thumbnails are external placeholders.** `https://cdn.formnexa.dev/thumbs/{slug}.jpg` is not a FORMNEXA-owned or served file. The UI has no fallback if it fails. Thumbnails need an explicit migration/import decision: keep external URLs, replace with generated/uploaded images, or mark missing.
6. **`preview_file` is stale/redundant.** Seed values are `previews/{slug}.jpg` (not 3D), and the API ignores them in favor of the first GLB/GLTF row. Keeping it is useful for legacy compatibility, but new writes should derive the primary from `model_files` and the field should be documented as legacy/deprecated.
7. **Schema gaps.** `model_files.format` is free text and its comment mentions OBJ/STEP that are not implemented. `model_files` lacks MIME, purpose, current/superseded state, scan state, positive-size/checksum constraints and a unique storage key. `models.visibility` lacks a check constraint. These are not urgent for the empty seed, but they will let bad data in once uploads exist.
8. **Thin tests.** Model tests assert list/detail/404/file metadata/no storage path. There are no tests for uploads, authorization, states, replacement, deletion, delivery headers, quotas or storage cleanup.
9. **Legacy attribution.** The four seed models reference authors without slugs or account links. They can remain public curated entries with no owner, but the UI should not imply a clickable creator profile. Any backfill needs an explicit mapping, not an automatic user_id assignment.
10. **Collections are unrelated.** `collections` is model-only, unowned and empty. It is not part of this audit’s implementation scope; changing model ownership does not fix it.

---

## 2. Missing functionality (summary)

The following capabilities are absent today and are required by the next phase:

- Authenticated model creation and metadata editing.
- Creator/account ownership and attribution; enforcement that a creator owns their models.
- Draft and published states, plus private/unlisted visibility, publish/unpublish and public filtering.
- Authenticated multipart upload with content validation, size/quota checks, SHA-256 and safe storage keys.
- Model file replacement and deletion with safe blob cleanup and no live database reference to missing bytes.
- Public download and preview endpoints that re-check model status/visibility and never expose storage paths.
- Thumbnail upload/validation/storage and a fallback when no thumbnail exists.
- Real GLB/GLTF preview serving and integration with `model-viewer`, including loading/error/fallback states.
- Model-specific quotas, upload rate limits, abuse protection and, for public launch, malware/unsafe-file handling.
- Ownership/visibility constraints and indexes in the schema; migration and rollback strategy.
- Frontend routes/forms/workflows, EN/CS copy, accessibility and regression tests.
- A deliberate decision for legacy seed authors and thumbnails.

---

## 3. Recommended implementation design

### 3.1 Design principles and reuse boundaries

1. **Reuse the proven plumbing, not the entity.** Reuse `AssetStorage`, `LocalAssetStorage`, `asset_validation.py`, quota logic, auth/CSRF dependencies, delivery headers and cleanup patterns. Do not reuse `ProjectAsset` as the model file entity.
2. **Keep model and project aggregates separate.** A model is a standalone catalog item; a project is a creator build that may contain a model. Later, a project can reference a model or contain its own copy; that relationship should be explicit and not implied by one table.
3. **Extend `authors`, do not add `creators`.** `authors` is already the public identity and is linked to `users` through `user_id` by migration `0004`. A creator profile is the author row. New models should use that row as `author_id` and the user as `owner_user_id`.
4. **Additive schema first.** Add nullable/new columns with defaults, constraints and indexes; keep `preview_file` and existing public responses working. Do not drop or rename columns in the first migration.
5. **Draft by default, publish explicitly.** New models are private drafts. Public visibility is a deliberate transition with completeness checks. This is the same pattern as projects.
6. **Server-authoritative validation.** Client checks are UX only. Extension, MIME, content, size, quota and ownership are enforced on the server; storage paths are never accepted from clients.
7. **No speculative microservices.** A modular monolith with one API process and, only if needed, one background worker for scanning/processing is sufficient. Do not introduce a separate file service or message bus for a small catalog.

Decision summary:

| Decision | Recommendation | Why |
|---|---|---|
| Model entity | Extend existing `models`/`model_files`; add owner/status/visibility and file lifecycle fields | Preserves catalog/read API and seed data; avoids a parallel library |
| Creator identity | Use `authors` + `users.user_id` | Already the public identity; no duplicate accounts/profiles |
| Storage | Reuse `AssetStorage`/local root now; keep the storage interface for S3 later | Avoids duplicating upload/write/cleanup logic; object storage can replace the implementation |
| File entity | Separate `model_files` with purpose/current/scan metadata | Models need a primary file, optional thumbnail/source, replacement history and scan state; project assets have different semantics |
| Preview formats | GLB and self-contained glTF 2.0 for preview; STL/3MF downloadable but not previewed until conversion | Matches current viewer and avoids fake previews |
| Thumbnails | Uploader-supplied image in phase 1; no automatic 3D thumbnail generation | Automatic thumbnails need a renderer/image pipeline and new dependencies; an uploader thumbnail is safe and useful immediately |
| Legacy seed models | Keep public/curated, `owner_user_id = NULL`; no automatic ownership | No safe mapping from seed authors to accounts; explicit backfill later if desired |

### 3.2 Ownership and creator attribution

- An authenticated user must have a creator profile (`Author` row with `user_id = user.id`) to create/upload/publish a model. Use the existing `get_creator_for_user(db, user.id)` helper. If none exists, return a clear 409/403 (“Create a creator profile before uploading a model”) and do not auto-create one. The frontend should reuse the existing Creator-profile guard pattern.
- On model creation, set `owner_user_id = user.id` and `author_id = creator.id`. Do not accept an author/user id from the client. The public DTO should expose `author_slug` when the author has a slug so the UI can link to `/creator/{slug}`; legacy authors with null slug can remain display-only text.
- `owner_user_id` should be nullable for legacy seed rows, but the application must require it for every new model. If an account is deleted, decide explicitly: `ON DELETE CASCADE` removes owned models/files (consistent with projects) or `RESTRICT` prevents deletion while models exist. Recommend cascade plus a soft-delete/retention policy later; hard delete should be an explicit account-deletion flow.
- A model should not have multiple owners in this phase. If collaboration is needed later, add a separate `model_creators`/collaborator table rather than overloading `owner_user_id` or `author_id`.
- Legacy seed models remain public curated rows with `owner_user_id = NULL` and their existing `author_id`. They are read-only through the new owner APIs. The frontend can show the author name without a creator link. An explicit migration/backfill can map selected legacy authors to accounts later, with review and audit; do not do it implicitly.
- Model ownership checks must be SQL-scoped to the session user, exactly like projects. Foreign or non-existent model/file IDs return 404 to avoid leaking existence. CSRF remains required for all mutations.

### 3.3 Draft/published states and visibility

Proposed states:

| Status | Visibility | Public listing | Public detail | Owner access | Notes |
|---|---|---|---|---|---|
| `draft` | `private` | No | 404 | Yes | Default for new models; incomplete uploads allowed |
| `published` | `public` | Yes | 200 | Yes | Listed/searchable; files downloadable/previewable |
| `published` | `unlisted` | No | 200 via direct URL | Yes | Direct link only; not in search/listing; files reachable by direct model/file URL |
| Any | any other value | No | 404 | Owner only if valid owner | Invalid values should be prevented by a check constraint; legacy data should be audited |

Rules:

- New models are created as `status='draft'`, `visibility='private'`. The client cannot set these fields.
- `POST /api/models/me/{slug}/publish` requires a creator owner, a valid primary 3D file, required metadata (title, description, category/license as policy requires) and, if the product decision requires it, a thumbnail. It sets `status='published'` and the chosen visibility (`public` default, optional `unlisted`). It should reject if the primary is missing, stale, missing blob, or fails validation.
- `POST /api/models/me/{slug}/unpublish` sets the model back to `draft`/`private` (or an equivalent “unpublished” state) and preserves files/edits. Public detail/file endpoints must immediately return 404. Re-publish is explicit.
- Public listing/search filters `status='published' AND visibility='public'`; unlisted is excluded from listing/search but direct detail/file URLs work. This mirrors project semantics.
- Public detail returns 404 for draft/private and for unknown/non-owned private models. It returns 200 for published public/unlisted. File download/preview re-checks the parent model’s current status/visibility on every request, so unpublishing immediately removes access.
- Add database check constraints for `status IN ('draft','published')` and `visibility IN ('private','unlisted','public')`. Backfill existing rows to `published`/`public` (they are currently public), then set defaults `draft`/`private` for new rows. Do not change existing seed visibility.
- A draft can be edited, have files replaced, and be deleted. A published model can be edited metadata/files but unpublish before destructive changes if product rules require; at minimum, replacement/deletion are owner actions and public access disappears when the file/model is removed.

### 3.4 Supported formats and validation

Proposed model formats:

| Format | Purpose | Preview | Validation / notes |
|---|---|---|---|
| `.glb` | Primary 3D | Yes | Existing GLB header/chunk/JSON/asset version/BIN checks; add accessor/buffer limits and external-URI checks for embedded JSON; reject truncated/inconsistent lengths |
| `.gltf` (glTF 2.0) | Primary 3D | Yes only if self-contained | Parse JSON, require `asset.version == "2"`, reject `http/https/file` URIs in buffers/images/textures unless explicitly allowed; require embedded buffers or data URIs; validate buffer/accessor/image references; full `gltf-validator` integration later |
| `.stl` | 3D download | No | Reuse binary/ASCII structural checks; cap triangles/size; ASCII must be valid and bounded; no preview until converter |
| `.3mf` | 3D download | No | Reuse ZIP inspection; add entry count/compression ratio and per-entry limits; no extraction; reject traversal/absolute paths; cap uncompressed size |
| `.png`, `.jpg/.jpeg`, `.webp` | Optional thumbnail | Image preview | Reuse image validators; add max dimensions/pixels (decompression-bomb protection), reject animation/multiple frames if thumbnails must be single-frame; no SVG |
| OBJ, STEP, IGES, SVG, executables, other archives | Not supported | No | Reject with a clear 415/422 message; do not silently accept by extension/MIME |

Validation principles:

- Trust content, not extension or client-supplied MIME. Sniff magic bytes/structure and canonicalize format.
- Enforce per-file, per-model and per-account limits before/while storing. Proposed starting values (configurable): primary 3D 100 MiB, thumbnail 20 MiB, max 3 files per model (1 primary, 1 thumbnail, 1 source) or 5 files if product requires source files, model total 250 MiB, account 2 GiB for models; these can be separate from project asset quotas. Revisit after real upload data.
- GLB: check header length equals file length, chunk order/JSON/BIN, JSON object, `asset.version == "2"`, and bound the number/size of accessors/meshes/materials/textures; reject external URIs. The current validator is a good start but is not a full glTF validator; do not claim it validates semantics.
- glTF: parse JSON safely (no object nesting abuse beyond normal limits), validate references and buffer byte offsets/lengths, reject external URIs, and cap total embedded buffer/texture memory. If using a validator, run it offline/on bytes and ensure it does not fetch remote resources.
- STL: binary triangle count must match file length; ASCII must start with `solid`, contain `endsolid`, have vertex counts divisible by 3, and be size/triangle bounded. No NUL bytes in ASCII.
- 3MF: ZIP signature, required `[Content_Types].xml`, `_rels/.rels`, `3D/3dmodel.model`, safe entry paths, no absolute/`..` traversal, entry count/compression ratio/uncompressed cap, XML well-formed root `model`; do not extract. Do not trust file names inside the archive for storage.
- Images: validate signatures/structure/CRC/EOI/RIFF as currently done; add width/height/pixel caps and reject multi-frame/animated images for thumbnails if the viewer cannot handle them. Serve with detected MIME and `nosniff`.
- Malware scanning is separate from format validation. Content validation is not antivirus. For public launch, use an asynchronous scan/quarantine flow (e.g. ClamAV or a managed scanner) and require a clean result before public publish, or explicitly accept the residual risk for trusted-creator-only uploads. Do not claim AV coverage in the audit.
- Add file metadata: canonical format, detected MIME, original display filename, SHA-256, size, purpose, scanner status, parser/version if applicable, timestamps. Never store a client-supplied path or absolute filesystem path.

### 3.5 File metadata, checksums and storage

Proposed `model_files` additions (conceptual; no migration is applied in this phase):

- `id` (bigint PK), `model_id` FK `ON DELETE CASCADE`, index.
- `filename` (public display filename, 255, non-blank), `original_filename` optional if `filename` is sanitized; keep one clear display name.
- `format` constrained to `glb`, `gltf`, `stl`, `3mf`, `jpg`, `png`, `webp` for this phase; canonical extension, not client MIME.
- `mime_type` detected, non-null.
- `size_bytes` positive, matches stored size.
- `storage_path` internal random key, non-null for new rows, unique; never serialized. (The existing column name can be retained to reduce migration churn; document it as an internal key, or rename in a separate reviewed migration.)
- `checksum` SHA-256 hex, 64 chars, non-null; compute while streaming/reading bytes.
- `purpose` constrained to `primary`, `thumbnail`, `source`; a model has at most one current primary and one current thumbnail.
- `is_current` boolean default true; `superseded_at` nullable; partial unique index for one current row per `(model_id, purpose)`.
- `scan_status` constrained to `pending`, `clean`, `infected`/`failed`; default `pending` for uploads; publish requires clean for public release if the policy requires scanning.
- `created_at`, `updated_at`; maybe `uploaded_by_user_id` for audit (derive from owner, but useful).
- Optional `parser_version` / `validation_summary` for debugging; not exposed publicly.

Storage behavior:

- Reuse `LocalAssetStorage`/the `AssetStorage` protocol. Keep bytes outside PostgreSQL and outside the web root. Use random keys, two-level directories, temporary files, atomic rename, fsync, and strict key/path validation.
- Write the blob before committing metadata; if the commit fails, delete the blob. If blob deletion after commit fails, leave an orphan that is not referenced/served; run a cleanup job for orphan keys older than a retention window.
- On model/file delete, delete/commit metadata first, then best-effort delete blobs. A crash can leave an orphan blob, never a live row pointing at a missing file. A missing blob for a referenced file should make publish/download fail closed (404/500) and be detectable by a health/integrity check.
- For replacement: validate/upload the new file, insert a new `model_files` row with `is_current=true`, mark the old current row `is_current=false` and set `superseded_at`, update any model preview pointer, and commit in one transaction. If the commit fails, delete the new blob and keep the old current file. After commit, optionally delete the old blob; retention may keep it for rollback/audit. Public cache keys should include the new file ID/version so old previews do not serve stale bytes.
- For deletion: reject deleting the current primary unless a replacement has been uploaded/current, or demote the model to draft/private if product rules allow deletion of the primary. Deleting a thumbnail/source is straightforward. Deleting the model cascades file rows and cleans blobs best-effort. Owner-only; public access disappears after commit.
- Quotas: count current rows (and optionally superseded rows within retention) per owner/asset type. Decide whether model storage shares the 1 GiB project quota or has a separate model quota. Recommendation: separate model quota for predictable library limits, with a unified account quota optional later; do not let one area silently consume the other. Enforce at upload time and handle race conditions with a transaction/advisory lock or conservative pre-check plus post-check.
- Backups: include the storage root and database; test restore. S3-compatible storage can replace `LocalAssetStorage` later without changing routes/services, but the interface must support streaming, existence, delete and perhaps ranged reads. Do not expose S3 keys directly; use same-origin routes or short-lived signed URLs after visibility checks.

### 3.6 API endpoint specifications

Base path `/api`. The exact final contract can be refined during implementation; these are the proposed shapes.

Public read/delivery:

| Method/path | Auth | Behavior |
|---|---|---|
| `GET /api/models?q&category&limit&offset` | None | Published/public only; unlisted excluded; pagination/validation as today; total reflects the filtered set |
| `GET /api/models/{slug}` | None | 200 for published public/unlisted; 404 for draft/private/unknown; metadata, files with safe URLs, `preview3d` derived from current primary; no storage paths/checksums |
| `GET /api/model-files/{file_id}/download` | None | 200 only if parent model is published public/unlisted; attachment; detected MIME; sanitized filename; 404 otherwise; re-check parent each request |
| `GET /api/model-files/{file_id}/preview` | None | 200 for previewable formats (GLB/GLTF/images) and published public/unlisted; inline; 404 otherwise; no preview for STL/3MF |

Owner workflows:

| Method/path | Auth | Behavior |
|---|---|---|
| `POST /api/models` | Creator + CSRF | Create draft/private; body title, description, optional category_id/license_id, optional slug (auto-generated if omitted); returns owner DTO with status/visibility/files; 409 duplicate slug; 403/409 if no creator profile |
| `GET /api/models/me?status&visibility&limit&offset` | Creator + session | Owner’s models including drafts/private/unlisted/public; no public filtering; pagination |
| `GET /api/models/me/{slug}` | Creator + session | Owner detail with all files (including superseded/current), thumbnail, `preview3d` for owner; 404 for non-owned |
| `PATCH /api/models/me/{slug}` | Creator + CSRF | Update title/description/category/license; slug immutable in this phase or changeable only while draft (choose one); 404 non-owned; 422 validation |
| `POST /api/models/me/{slug}/files` | Creator + CSRF, multipart `file` + `purpose` (`primary`/`thumbnail`/`source`), optional display metadata | Validate/storage/commit; new primary replaces current primary; new thumbnail replaces current thumbnail; source appends; returns file DTO with URLs; 413/422/409 quota/duplicate; 404 non-owned |
| `GET /api/models/me/{slug}/files` | Creator + session | List files with current/superseded flags, purpose, format, size, checksum (owner-only), URLs |
| `DELETE /api/models/me/{slug}/files/{file_id}` | Creator + CSRF | Delete file; reject current primary deletion unless replacement exists or demote model; 204; 404 non-owned; cleanup best-effort |
| `POST /api/models/me/{slug}/publish` | Creator + CSRF | Body optional visibility (`public` default, `unlisted`); validate completeness; set published/visibility; return owner DTO; 422 incomplete, 404 non-owned |
| `POST /api/models/me/{slug}/unpublish` | Creator + CSRF | Set draft/private; preserve files; return DTO; 404 non-owned |
| `DELETE /api/models/me/{slug}` | Creator + CSRF | Delete model/files/blobs best-effort; 204; 404 non-owned |

Error/security rules:

- Unauthenticated mutations: 401. Missing/invalid CSRF: 403. Non-creator or no profile: 403/409 with a clear code. Cross-owner/not found: 404 (do not reveal ownership). Validation: 422. Too large: 413. Quota: 409/429 as appropriate. Rate limit: 429 with `Retry-After`. Storage failure: 500/503 without internal paths.
- All mutations derive user/model/file ownership server-side; never accept `owner_user_id`, `author_id` or `user_id` from the client. Public file endpoints re-read the parent model and its current status/visibility.
- CSRF via the existing `X-CSRF-Token` + session cookie pattern; multipart uploads must include it. Do not add bearer tokens or expand CORS.
- Idempotency: not required for the first version; document that retries may create a new file/version. If product needs exactly-once uploads, add an idempotency key and store its result; do not overcomplicate the first phase.
- Response DTOs: public DTOs exclude storage keys, checksums, owner user ids and internal flags; owner DTOs may include checksum/current/superseded metadata. Add `author_slug` to public model responses when available.

### 3.7 Storage architecture and delivery

- Use the existing storage abstraction and local root for phase 1; document the path as `FORMNEXA_ASSET_STORAGE_ROOT` (or a dedicated model subroot if operational isolation is required). The storage interface should stay the seam for S3-compatible object storage later.
- Never serve files from a static directory or expose `storage_path`. Use same-origin API routes that resolve the file ID, load metadata, re-check model ownership/status/visibility, verify the blob exists, and stream it.
- Downloads: `Content-Disposition: attachment`, detected MIME, sanitized UTF-8 filename (`filename*`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-origin` (or a deliberate public policy), `Cache-Control` appropriate to sensitivity. Previews: `inline`, detected MIME, same hardening; GLB is binary and should not be executed as HTML/JS. Consider `Content-Security-Policy: sandbox` and `Cross-Origin-Resource-Policy` for inline previews if the browser context allows; validate with the chosen viewer.
- Range requests: if `model-viewer` or downloads need ranges, implement `Accept-Ranges: bytes`/206 or rely on the storage server; the current project delivery streams without range support. Document the choice. Avoid loading multi-hundred-MB files without progress/range support.
- Caching: public file URLs should be versioned by file ID and immutable content; use `public, max-age=..., immutable` only if the file ID/content never changes and the URL is not reused. Owner/private content should be `private, no-store` or short cache. Unpublishing must invalidate or bypass caches; same-origin checks plus short TTL/signed URLs are safer than long-lived public caches for unlisted/private transitions.
- Quotas and cleanup: a periodic job can find orphan blobs (no current metadata) and delete them after retention; it must not delete a blob referenced by any row. A missing-blob check should be part of publish/download and a health/integrity report. Keep retention for superseded files configurable (e.g. 7–30 days) for rollback/audit.
- If object storage is introduced, keep visibility checks server-side; signed URLs must be short-lived, scoped to one file, and invalidated when the model is unpublished/deleted if the product requires. Do not use long-lived public signed URLs for private content.

### 3.8 Authorization matrix

| Actor | Public list/detail | Public file download/preview | Create/edit model | Upload/replace/delete files | Publish/unpublish | Delete model |
|---|---|---|---|---|---|---|
| Anonymous | Yes for published/public/unlisted detail (unlisted direct); list excludes unlisted | Yes for published/public/unlisted | No (401) | No | No | No |
| Authenticated, no creator profile | Same public data | Same public data | No (403/409) | No | No | No |
| Creator, owner | Same public data | Same public data | Yes (own drafts/published) | Yes (own) | Yes (own) | Yes (own) |
| Creator, non-owner | Same public data | Same public data | 404 | 404 | 404 | 404 |
| Future admin/moderator | Policy-dependent | Policy-dependent | Explicit role later | Explicit role later | Explicit role later | Explicit role later |

Rules: authentication for mutations; CSRF; creator profile for model writes; ownership in SQL; 404 for cross-owner; no client-supplied identity; public endpoints re-check current status/visibility; no existence leak for private/draft. There are no roles/collaborators in this phase; adding them later should be additive and explicit.

### 3.9 Frontend changes

- **Routes:** `/workspace/models/new` and `/cs/workspace/models/new` for model creation; `/workspace/models` and `/cs/workspace/models` for drafts/owned models; `/workspace/models/[slug]/edit` and `/cs/...` for metadata/files/publish; reuse the existing Creator-profile guard (redirect to localized `/creator/edit` when no profile). No visual redesign; reuse cards, badges, forms, buttons, error/empty states.
- **Workflow:** create draft → upload primary/thumbnail/source → see validation/storage status → preview GLB/GLTF → publish public/unlisted → share. If not ready, stay draft/private. Edit metadata/files, replace primary, delete source/thumbnail, unpublish, delete model. Show clear states: uploading, validating, stored, published, unlisted, draft, error, quota exceeded, unsupported format, scan pending/clean.
- **Components:** a `ModelUploadForm` (metadata, file input, purpose, progress, client-side type/size hints, CSRF, submit), a `ModelFileManager` (list current/superseded, replace primary, delete, preview thumbnails), `ModelPublishActions` (publish/unpublish, visibility choice), and an updated `Model3DBlock`/preview that takes a primary file URL and a poster thumbnail, shows loading/error/retry, and for non-preview formats shows a download-only card with a clear message instead of a fake viewer. Reuse `ModelMedia` for thumbnails; add a fallback placeholder when the thumbnail URL fails or is null.
- **Data layer:** add typed server/client helpers in `lib/server-api.ts` / `lib/client-api.ts` and a same-origin `/api/[...path]` proxy for mutations; keep ownership/CSRF server-side. Public pages use server components/fetches; interactive upload/publish can use client components. Do not expose storage paths or accept model/file ids from untrusted clients for ownership decisions.
- **Public model detail:** show thumbnail with fallback, 3D preview for GLB/GLTF, download links for all files, explicit “preview unavailable” for STL/3MF with download CTA, file table with sizes/formats/download/preview where allowed, and creator link when `author_slug` exists. Preserve existing EN/CS structure; add keys for upload/publish/file states. Keep metadata/content in source language; only UI copy is localized.
- **Creator page:** optional addition of a model count/grid using the existing creator profile; at minimum, model detail/cards should link to the creator when a slug exists. Do not duplicate creator data; reuse `CreatorProfile`/`CreatorSummary`.
- **Accessibility/responsive:** keyboard-operable file upload/preview controls, alt text, focus states, loading/error announcements, no motion dependence, mobile layout, reduced motion. The viewer is already a client component; keep it lazy/click-to-load so pages do not block on large models.
- **Tests:** route guard for both locales and unauthenticated users; form validation/progress/error; publish/unpublish; file replace/delete; viewer loading/error/retry; no viewer/fake preview for unsupported formats; thumbnail fallback; i18n/key parity; typecheck/lint/build.

### 3.10 Test plan

Backend (pytest; SQLite plus PostgreSQL 17 in CI):

- Validation unit tests: GLB valid/truncated/bad chunk/bad JSON/bad version/missing BIN; glTF valid/external URI/bad references/oversized; STL binary/ASCII/truncated/too many triangles; 3MF valid/missing entries/traversal/zip bomb/too many entries; PNG/JPEG/WebP valid/truncated/bad CRC/over dimensions; unsupported extensions/MIME/empty; safe filenames/traversal.
- Service/integration tests: create draft as creator; no creator profile; unauthenticated; CSRF; cross-owner 404; upload primary/thumbnail/source; validation rejection; quota per file/model/account; storage key randomness; metadata/checksum/size; current/superseded behavior; replacement keeps old current false and new true; publish incomplete/success/public/unlisted; unpublish makes public 404; public list excludes draft/unlisted; detail 404/private; file download/preview headers/content/type; unpublishing removes file access; delete file/model cleanup/orphan behavior; missing blob fail-closed; migration upgrade/downgrade; seed counts/existing models still public; SQLite/PostgreSQL parity.
- Abuse/security tests: oversized upload, rate limit, duplicate/conflicting metadata, path traversal in filenames/archive entries, external glTF URIs, zip bomb, image decompression bomb, no storage path/checksum leakage, CSRF, cross-account access, cache/visibility transitions if applicable.

Frontend (Vitest/Testing Library, typecheck, lint, production build):

- Creator guard for `/workspace/models/new` and `/cs/...`: anonymous → login; no creator → localized creator setup; creator → form.
- Upload form: metadata validation, file type/size hints, progress, success/error, CSRF/proxy usage, no fake success on API failure.
- File manager: list, replace primary, delete source/thumbnail, current/superseded labels, download/preview links, empty states.
- Publish/unpublish: visibility choice, incomplete state, success/error, locale preservation.
- Viewer: loading, loaded, error/retry, click-to-open, no viewer for null/unsupported, poster/thumbnail fallback, download-only fallback for STL/3MF.
- Public detail: file table, download links, creator link when slug exists, no storage path/checksum, EN/CS copy, responsive/accessibility basics.
- Regression: existing model list/detail/404, project/creator/workspace flows, i18n key parity, typecheck/lint/build.

Migration/CI: run SQLite and PostgreSQL 17 upgrade/downgrade; seed counts; existing model responses remain compatible; Docker image build/health; full backend/frontend jobs; optionally a Playwright smoke test for upload/publish if the project adds one later. Do not claim e2e coverage that is not implemented.

### 3.11 Migration and backward compatibility

- **Additive, no destructive changes.** New columns/tables with defaults/constraints/indexes. Keep `models.preview_file` and `model_files.storage_path` names/roles for compatibility; document them. Do not drop columns or rewrite seed rows.
- Backfill strategy: adding `models.status` NOT NULL requires a backfill. Set existing rows to `published` (they are currently public), then set server default `draft`; add `visibility` checks after auditing values; existing visibility values are `public`, so they pass. `owner_user_id` stays NULL for legacy rows. `model_files` is empty, so new NOT NULL columns/defaults are straightforward; if it is not empty, backfill a current primary from the first GLB/GLTF or existing `preview_file` only if it is a valid 3D file, otherwise mark `is_current=false`/`scan_status='failed'` and require repair. Do not invent a preview URL for seed thumbnails.
- API compatibility: public list/detail keep existing fields; add optional fields (`author_slug`, file URLs, status) rather than removing/renaming. `preview3d.url` remains null for legacy models until a file and route exist; new published models with a GLB/GLTF primary get a same-origin preview URL. Clients should tolerate null and missing optional fields.
- Rollout: deploy schema/API first (endpoints can be dormant or used internally), then enable the frontend workflow behind a feature flag if needed. Publish behavior must be explicit; do not auto-publish on upload. Seed models remain public/curated; new uploads start as drafts.
- Rollback: expand-contract; a downgrade should restore the prior schema but must account for uploaded blobs/metadata. Prefer a backup/export before destructive rollback; do not delete blobs solely because a migration rolls back. If a new column is dropped, ensure no app references; keep the change reversible in development and tested in CI.
- Legacy data: no automatic owner assignment. If backfilling legacy authors/accounts, use an explicit mapping table/manual review, audit the change, and keep models readable if the mapping is incomplete. Seed thumbnails: keep external URLs only if acceptable; otherwise replace with placeholders/uploaded images in a separate content migration; never guess a local path.

### 3.12 Risks, dependencies and open decisions

| Risk / dependency | Impact | Mitigation / phase |
|---|---|---|
| Untrusted 3D/image files cause DoS (huge meshes/textures, zip bombs, decompression bombs) | Availability, memory/storage exhaustion | Size/triangle/entry/pixel limits; streaming/spool; quotas/rate limits; validation; optional async processing/scan; reject/limit; monitor |
| Malware/polyglot files | Security/trust | Content validation is not AV; add scanning/quarantine for public launch or restrict to trusted creators; serve with hardening headers |
| glTF external URIs / remote references | SSRF-like server fetches if validator fetches; unexpected client requests; content leakage | Reject external URIs in model files; embed/data URIs only; validator must not fetch; review future 3MF/OBJ importers |
| Storage exhaustion / quota races | Cost/availability | Per-file/model/account quotas; atomic pre/post checks; cleanup; monitoring; separate model quota |
| Orphan blobs / missing blobs | Cost; broken downloads | Commit blob before metadata; delete after commit; orphan sweeper; integrity check; fail closed on missing |
| Replacement races / double publish | Wrong current file/state | Transactions/row locks; one current primary per model; explicit replace/unpublish; idempotency if needed |
| Legacy data/attribution | Wrong owner/creator links; user confusion | Keep seed unowned/read-only; explicit backfill mapping; audit; do not auto-assign |
| SQLite/PostgreSQL differences | Migration/constraint bugs | Test both; use portable DDL/constraints; avoid dialect-specific features in the first migration |
| Process-local rate limiter/single worker | Weak abuse protection across replicas | Keep single worker until shared limiter/edge; add Redis/Postgres limiter or WAF/rate limiting at deployment |
| No CDN/signed URLs | Performance/cache/revocation | Start same-origin; add CDN/signed URLs later with short TTL and server-side visibility; unpublish invalidation |
| AV/worker not implemented | Public launch risk | Phase 2/3 scanning/quarantine; or trusted-creator-only public release; document residual risk |
| New dependencies/worker | Scope/complexity | Reuse existing validators first; add `gltf-validator`/AV/worker only when justified; audit explicitly forbids new dependencies now |
| Legal/copyright/licensing | Takedown/abuse | License selection, creator attestations, moderation/takedown process; out of technical scope but needed for public launch |
| i18n/copy/accessibility | Usability | EN/CS keys, locale-preserving routes, labels/errors, keyboard/screen-reader checks |

Open decisions for the product owner:

1. Should model uploads share the project account quota or have a separate model quota?
2. Is `.gltf` with external resources allowed, or only self-contained GLB/glTF? Recommendation: only self-contained for preview.
3. Are STL/3MF acceptable for publish without preview, or should the library be GLB/GLTF-only initially? Recommendation: allow download, label “preview unavailable”.
4. Who is allowed to publish publicly: any verified creator, or moderated/trusted creators? Affects scanning/quarantine.
5. Are legacy seed models meant to remain unowned/curated, or should they be backfilled to specific accounts?
6. Are seed thumbnails external URLs acceptable, or must they be replaced/stored?
7. Maximum realistic model size and account quota based on real use; proposed starting values need tuning.
8. Should model files support source/auxiliary files (e.g. source project, textures) beyond primary/thumbnail, or only one primary + thumbnail?

---

## 4. Proposed implementation phases

**PHASE 1.7 itself is audit/planning only.** The following are proposed next steps, not scheduled or implemented work.

### Phase A — Schema and API foundation

- Additive migration for `models.status/visibility/owner_user_id` (with backfill/defaults/constraints/indexes) and `model_files` lifecycle columns/constraints/indexes.
- Service layer: create draft, owner-scoped read/update, file metadata/storage orchestration (or stub), publish/unpublish validation, public DTO mapping.
- API endpoints for owner create/read/update/publish/unpublish/delete and public file delivery; tests for auth/CSRF/ownership/state/validation; no UI required.
- Exit criteria: migration clean on SQLite/PostgreSQL; existing public models still return 200; new endpoints return correct 401/404/422/409; no storage paths/checksums in public responses; full suite green.

### Phase B — Upload, validation, storage, quotas and replacement

- Wire uploads to storage/validation; enforce limits/quotas; SHA-256; current/superseded logic; replacement/deletion cleanup; missing-blob/integrity handling; optional scan status.
- Add thumbnail upload/validation (with dimension caps) and file/download/preview routes with hardening headers.
- Tests: valid/invalid files, quotas, replacement, deletion, cleanup, headers, cross-owner, visibility transitions, migration/Postgres.
- Exit criteria: a creator can upload a draft primary/thumbnail, replace/delete, publish/unpublish, and a public visitor can download/preview only allowed files; no orphan/live-broken references; full suite/CI green.

### Phase C — Frontend and UX

- Model create/edit/list routes, Creator guard, upload form, file manager, publish/unpublish, public detail file links/preview/fallback, EN/CS copy, accessibility/responsive, tests.
- Integrate `model-viewer` with primary GLB/GLTF URL and thumbnail poster; show loading/error/retry and download-only fallback for STL/3MF; no fake preview.
- Exit criteria: creator can complete a draft → upload → publish → share flow; visitor can preview/download allowed models; all regression tests/build/typecheck/lint pass; i18n/key parity.

### Phase D — Hardening and operations (before/at public launch)

- Malware/unsafe-file scanning/quarantine (or explicit trusted-creator policy), background worker/queue if needed, CDN/signed URLs, monitoring/alerting, backup/restore, orphan cleanup, abuse/takedown, legacy backfill/thumbnail migration, collections/ownership if in scope, project-model linking if in scope.
- Exit criteria: security/acceptance tests pass, operational runbooks/backup restore tested, public launch risk accepted/documented.

Dependency note: Phase A/B can proceed without the frontend; Phase C depends on stable API contracts and storage behavior. Phase D depends on product decisions about scanning/trusted upload and on operational capacity. No speculative service split is required; a worker is optional until scanning/processing is needed.

---

## 5. User experience

The model library should feel like part of FORMNEXA, not a separate file dump:

1. **Creator prepares:** signs in, has a Creator profile (or is redirected to localized profile setup), opens “New model” from the workspace.
2. **Authoring:** enters title/description, chooses category/license, uploads a primary 3D file and optional thumbnail/source. The UI shows progress, validation errors and storage state; no storage paths or technical jargon unless helpful.
3. **Review:** sees the model as a draft/private card, previews GLB/GLTF in the viewer, checks thumbnail/file list, and can replace/delete files. If incomplete, publish is blocked with specific reasons.
4. **Publish:** chooses public or unlisted; the model appears in the right public surfaces (public listing/search for public; direct URL for unlisted). The creator gets a share link and clear status.
5. **Visitor:** browses/ searches, sees a thumbnail and 3D preview for GLB/GLTF, downloads files, and sees a clear “preview unavailable — download” state for STL/3MF. No fake viewer and no broken external thumbnails.
6. **Maintain:** edits metadata, replaces the primary, deletes files, unpublishes, or deletes the model. Public access disappears promptly; the creator sees drafts/private/unlisted states.

Standalone vs project: a creator can publish a standalone model, and later include/reference that model in a DIY project. Do not create a second account/creator identity or duplicate storage/licensing for the same asset. Reuse `authors`, the session/CSRF model, storage and delivery. The project-model relationship can be explicit later (reference or copy with provenance) without changing the model library’s core.

UX acceptance: a creator can finish a real upload/publish flow without knowing about storage paths; errors are actionable and localized; public visitors get a working preview or an honest fallback; mobile/accessibility/keyboard work; existing project/creator/workspace behavior remains intact; no visual redesign.

---

## 6. Security considerations

**Threat model:** unauthenticated visitors, malicious or careless creators, malicious file uploads, storage exhaustion, CSRF/session abuse, enumeration/private-data leakage, malicious redirects/URIs, supply-chain/dependencies, and operational accidents (deletion/overwrite).

**Controls:**

- Authentication + CSRF for all mutations; creator profile and ownership checks; server-derived identities; SQL-scoped ownership; 404 for cross-owner/private/draft; no client-supplied owner/author/user ids.
- Content-based validation with extension allowlist; canonical formats; detected MIME; magic bytes; structural checks; size/entry/pixel/triangle limits; safe filenames; no path traversal; no archive extraction; no execution of uploads.
- Storage outside the web root; random keys; atomic writes; strict path resolution; no static serving; API routes re-check metadata and parent visibility; downloads `attachment`, previews `inline`; `nosniff`, referrer policy, cross-origin policy, appropriate cache controls; sanitized filenames.
- Quotas/rate limits per user/IP/file/model/account; concurrency limits; request-size limits at proxy/API; monitoring/alerting; cleanup/orphan sweeper; missing-blob fail-closed.
- Unsafe/untrusted content: reject external glTF URIs; bound mesh/texture/buffer sizes; consider async scanning/quarantine and a clean-status requirement for public publish; document that content validation is not antivirus. If scanning is not in place, restrict public launch to trusted creators or accept the residual risk explicitly.
- Data protection: least-privilege DB/storage permissions; backups/restore; secrets management; audit logs for upload/publish/delete/unpublish (without secrets/file bytes); retention/deletion; account deletion behavior; copyright/takedown process.
- Frontend: no storing secrets in the browser; CSRF/proxy for mutations; escape/render user content as text (React default); avoid `dangerouslySetInnerHTML`; validate/throttle client actions but treat server as authoritative; accessible error/loading states.
- Operational: single-worker/process-local limiter limitation; add shared rate limiting/WAF/edge before multi-replica; dependency pinning; security headers; CORS restricted; no wildcard credentials; logs redacted; dependency/scanning CI.

**Residual risks to accept explicitly:** no AV/scanner in the current codebase; glTF validation depth is limited without a full validator; image dimension caps are not currently enforced; rate limiting is process-local/auth-only; no CDN/signed URL/revocation infrastructure; no WAF/DDoS protection; legacy external thumbnails; legal/copyright moderation is out of technical scope. These should be listed in the launch risk register, not silently claimed as solved.

---

## 7. Testing and acceptance criteria

### Current baseline (verified at audit time)

- Backend SQLite: **167 passed, 1 skipped** (168 collected), including the PostgreSQL marker.
- Frontend Vitest: **88 passed in 20 files**.
- The project asset suite (16 tests) and creator/project/auth suites remain the relevant existing coverage; model coverage is limited to metadata/read/404/file-metadata behavior.
- PostgreSQL 17, Docker build/health and production build are CI jobs; the audit itself does not change code, so those should remain green on the documentation commit.

### Acceptance criteria for the proposed implementation

**Must pass:**

1. A creator with a profile can create a draft, upload a valid primary GLB/GLTF (and optional thumbnail/source), and see current/superseded state; an un-creator/anonymous user cannot.
2. A draft/private model is absent from public listing/search and returns 404 publicly; a published public model is listed/searchable/detail-able; an unlisted published model is direct-URL accessible but not listed.
3. Publish fails closed when required metadata/files/blobs are missing/invalid; publish sets the intended visibility; unpublish immediately removes public/detail/file access (404) while preserving edits/files.
4. Upload validation rejects wrong content/extension, oversized files, zip bombs/path traversal, external glTF URIs (if in scope), oversized images, and unsafe filenames; storage keys are random/internal; no storage path/checksum leaks in public responses.
5. Replacement makes the new file current and the old file superseded; deletion removes metadata and cleans blobs best-effort; no live row points at a missing blob; missing blobs fail closed.
6. Download/preview return correct status/MIME/disposition headers and only for allowed models; cross-owner/private/draft requests 404; CSRF/ownership enforced.
7. Quotas (per file/model/account) and rate limits behave as specified; SQLite/PostgreSQL migrations and downgrades pass; existing seed models remain public/read-only; full backend/frontend suites, typecheck, lint, production build and Docker health pass.
8. Frontend: Creator guard in EN/CS, upload/publish/file workflows, viewer loading/error/retry, no fake preview for unsupported formats, thumbnail fallback, download-only fallback, i18n/key parity, accessibility/responsive checks.
9. Documentation/roadmap: this report is committed; ROADMAP is not marking planned features as implemented; any factual corrections are limited and explained.

**Should pass / product decisions:**

- Scanning/quarantine before public launch, or a documented trusted-creator-only policy.
- CDN/signed URLs and cache invalidation; backup/restore drill; abuse/takedown runbook.
- Legacy thumbnail/attribution migration decision; collections/ownership and project-model linking if in scope.
- Performance/load check with realistic model sizes; viewer bundle/initial page impact.

### Audit acceptance criteria

- This report accurately distinguishes implemented/partial/missing and cites current behavior.
- No application behavior changes, migrations, dependencies or visual redesigns.
- ROADMAP is updated only for factual corrections (the stale frontend count), with no feature claims.
- Documentation is committed and pushed; the exact commit SHA and CI result are reported.

---

## 8. Appendix

### Evidence map

- Catalog/read API: `apps/api/app/api/models.py`, `apps/api/app/schemas/content.py` (DTO types used by the web client), `apps/web/lib/api.ts`.
- Models/files: `apps/api/app/db/models.py`, `apps/api/app/db/alembic/versions/0001_init.py`, `0004_creators_projects.py`.
- Creator identity: `apps/api/app/services/content.py` (`get_creator_for_user`, `create_creator`), `apps/api/app/api/creators.py`, migration `0004`.
- Project asset reference implementation: `apps/api/app/services/asset_service.py`, `asset_validation.py`, `storage.py`, `asset_delivery.py`, `apps/api/app/api/projects.py`.
- Frontend: `apps/web/components/cards/model-card.tsx`, `apps/web/components/pages/model-detail-page.tsx`, `apps/web/components/viewers/model-3d-block.tsx`, `model-3d-preview.tsx`, `apps/web/lib/api.ts`.
- Tests: `apps/api/tests/test_models.py`, `apps/api/tests/test_project_assets.py`, `apps/api/tests/test_migrations.py`.
- Docs: `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/SECURITY.md`, `docs/ROADMAP.md`, `README.md`, `REPORT.md`.

### Current counts/commands

- Backend: `cd apps/api && .venv/bin/python -m pytest` → `167 passed, 1 skipped` (168 collected).
- Frontend: `cd apps/web && npx vitest run` → `20 files passed`, `88 tests passed`.
- These counts were verified during this audit. The audit did not modify code or tests.

### Terminology

- **Primary file:** the file used for the model’s 3D preview/download (GLB/GLTF preferred; STL/3MF allowed as download-only in this proposal).
- **Thumbnail:** optional image preview for cards/detail; uploader-supplied in phase 1.
- **Current/superseded:** replacement lifecycle; only current files are served/published unless an explicit retention/rollback rule says otherwise.
- **Draft/private:** owner-only, not public. **Published/public:** listed/searchable. **Published/unlisted:** direct URL only, not listed/searchable.
- **Model vs project:** a standalone catalog model vs a creator build that may contain/reference a model; separate aggregates in this phase.

### Open questions / recommended decisions

See 3.12. The recommended defaults are: separate model quota, self-contained GLB/glTF only for preview, STL/3MF download-only, any verified creator can publish with scanning/quarantine before public launch or a trusted-creator policy, legacy seed models remain unowned/read-only, and uploader-supplied thumbnails before automatic generation.
