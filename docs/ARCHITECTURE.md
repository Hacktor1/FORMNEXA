# FORMNEXA — Architecture: current system and target direction

**Status:** current implementation = PHASE 1.8B (model file upload & storage API) on top of PHASE 1.8A (model ownership & lifecycle) and PHASE 1.6 (Project Experience & Creator Workspace), PHASE 1.5.2 secure project asset upload/delivery, PHASE 1.5.1 creator identity and project ownership, PHASE 1.4 authentication, PHASE 1.3.1 brand/ecosystem copy and PHASE 1.3 localization. Sections 2.1–2.13 are facts about the current code; section 3 is the proposed target and is **not implemented**. The documentation for this phase is code-and-docs, not docs-only.

**Legend:** **Implemented** = present in the current code. **Proposed** = a design concept for the future, not in the database or API. **Vision** = long-term aspiration.

---

## 1. Purpose and scope

This document explains how FORMNEXA is built today and how it should grow into a platform for complete technical projects, not just a 3D model library.

It covers:

- the current FastAPI/Next.js/SQLAlchemy/Alembic system and its actual behavior;
- a proposed project-centric domain model built around **Project** and **ProjectAsset**;
- how assets, components, versions, creators, licenses and guides relate;
- how future PCB, firmware and manufacturing capabilities can plug in without microservices or a big-bang rewrite;
- the current/target gaps and the proposed evolution path.

It deliberately does **not** prescribe a complete migration, a new schema, or a service decomposition. The current project is small; the target should stay practical. The database and API contracts are documented separately in [`DATABASE.md`](DATABASE.md) and the API section below.

---

## 2. Current implementation (facts)

### 2.1 Runtime and topology

- **Web:** Next.js 16.4.6 App Router, React 19.3.1, TypeScript 6.0.3, Tailwind CSS 4. Server components fetch the API; client components are limited to interactive UI (mobile navigation, the 3D viewer, forms).
- **API:** FastAPI 0.165.0, SQLAlchemy 2.1.9 (synchronous engine), Alembic 1.20.1, Python 3.11, psycopg 3.3.9 / aiosqlite 0.22.0.
- **Database:** PostgreSQL 17 in Docker; SQLite locally. The API reads `DATABASE_URL` from the environment.
- **Topology:** one API process (Docker runs 4 uvicorn workers) and the Next.js front end. The web app calls the API server-side with `API_BASE_URL`; the address is not exposed to the browser as `NEXT_PUBLIC_*`. There is no separate auth service, file service, queue, search service or worker in the current build.
- **Deployment:** single-stage API Docker image, non-root `appuser`, entrypoint runs `alembic upgrade head` when `RUN_MIGRATIONS=true`, then uvicorn. `docker-compose.yml` runs the API and PostgreSQL 17; the web app is run separately (currently local development). Production deployment is not performed in this environment.
- **Current public surface:** `/healthz`, `GET /api/models`, `GET /api/models/{slug}`, the PHASE 1.4 `/api/auth/*` account routes, the PHASE 1.5.1 `/api/creators` and `/api/projects` routes (owner-scoped `/me` workflows plus public listing/detail), the PHASE 1.8A owner model routes (`/api/models/me` and `/api/models/me/{slug}` with publish/unpublish), the PHASE 1.8B model file upload/list/delete and owner/public download/preview routes, and the web routes `/`, `/explore`, `/models/[slug]`, `/creator/[slug]`, `/creator/edit`, `/projects`, `/projects/[slug]`, `/workspace`, `/workspace/projects/new`, `/workspace/projects/[slug]/edit` with `/cs` mirrors. Project asset uploads are implemented; model uploads are implemented with content validation, quotas, owner/public delivery and a real storage root outside the web root. Comments, versions, components/BOM and production specifications remain absent; thumbnail generation, 3D conversion and malware scanning are still absent. `users`/sessions/tokens support authentication; creator/project/model ownership is implemented for the account's own profile/projects/models, while roles, collaborators and team permissions remain proposed.

### 2.2 Repository map

```text
formnexa/
├── apps/
│   ├── api/
│   │   ├── app/
│   │   │   ├── api/          # health.py, models.py, auth.py
│   │   │   ├── core/         # config.py, middleware.py, security.py
│   │   │   ├── services/     # auth.py, email.py, rate_limit.py, model_lifecycle.py
│   │   │   ├── schemas/      # auth.py, models.py
│   │   │   └── db/           # session.py, models.py, alembic/
│   │   ├── tests/
│   │   ├── alembic.ini
│   │   └── pyproject.toml
│   └── web/
│       ├── app/
│       │   ├── page.tsx              # home: hero + featured models
│       │   ├── explore/page.tsx      # dynamic search/filter/pagination
│       │   ├── models/[slug]/        # detail page, loading, not-found
│       │   ├── 404/page.tsx
│       │   └── layout.tsx / globals.css
│       ├── components/               # cards, layout, viewers, ui, pagination
│       ├── lib/                      # api client, categories, formatting
│       ├── middleware.ts             # /models/:slug 404 status guard
│       └── package.json / tsconfig.json
├── infrastructure/docker/            # API image, entrypoint, compose
├── docs/                            # architecture, database, vision, roadmap, etc.
├── .github/workflows/ci.yml
└── README.md / REPORT.md
```

### 2.3 Request and data flow

1. The browser requests `/`, `/explore` or `/models/[slug]`.
2. Next.js server components call the FastAPI API server-side. Search is a native GET form on the homepage and `/explore`, so it works without client-side JavaScript.
3. `GET /api/models?q=&category=&limit=&offset=` validates input, filters to `status = 'published' AND visibility = 'public'`, searches slug/title/description and category, counts matches, and returns one page plus `total`. Ordering is by model id ascending. Invalid `limit` (1–500) or negative `offset` returns 422. `unlisted` models are excluded from this listing/search but remain directly addressable.
4. `GET /api/models/{slug}` returns one published `public` or `unlisted` model with metadata, a `files` array (`id`, `filename`, `format`, `size`, `created_at`) and `preview3d` (`supported_formats`, `format`, `url`). `storage_path` and `checksum` are not serialized. A missing, draft/private or foreign slug returns 404, so existence is not disclosed. Owner requests go to `/api/models/me` / `/api/models/me/{slug}` and bypass the public visibility gate only when the session owner matches.
5. `/explore` reads `page` (default 1; invalid values fall back to 1), sends `limit=12` and `offset=(page-1)*12`, computes `pages = ceil(total/limit)`, preserves `q`/`category` in pagination links, and handles an out-of-range page with a link to the last page. `/` uses `limit=12` for the hero/featured preview.
6. `/models/[slug]` calls the detail endpoint. A 404 calls `notFound()`; other API errors render an error state with a retry link. A middleware pre-check rewrites a missing model to `/404` with HTTP 404 so crawlers get a real status. If the API is unreachable, the middleware passes through and the page shows its error state.
7. Owner model mutations (`POST /api/models/me`, `PATCH`, `DELETE`, publish/unpublish) require a verified session and `X-CSRF-Token`; ownership comes from the session, the SQL predicate includes `owner_user_id`, and new rows start draft/private. Publishing fails closed with 409 without title/description or a current primary 3D file.
8. On a fresh container, the entrypoint runs `alembic upgrade head` when `RUN_MIGRATIONS=true`, then starts uvicorn.

### 2.4 Current API

| Method | Path | Behavior |
|---|---|---|
| GET | `/healthz` | Service/environment status, database reachability, request id, response time. |
| GET | `/api/models` | `q` (max 200; slug/title/description), `category` (max 120; slug), `limit` (1–500, default 100), `offset` (≥ 0). Returns `count` (rows in this page), `total` (public matches), `limit`, `offset`, `query`, `category`, `models`. Public only, and only `status='published' AND visibility='public'`; `unlisted` is excluded from listing/search but direct-URL accessible. Invalid limit/offset → 422. |
| GET | `/api/models/{slug}` | Public detail for a published `public` or `unlisted` model: metadata, `files` metadata, `preview3d` (`supported_formats`, `format`, `url`), `created_at`, `updated_at`, `status`, `visibility`. `preview3d.url` is `null` until a safe file-serving route exists. 404 for missing/draft/private/foreign models. |
| POST | `/api/models/me` | Create a draft/private model owned by the session user; requires a verified Creator profile and `X-CSRF-Token`. Returns the new owner DTO with 201. |
| GET | `/api/models/me` | List the session user's models (drafts/private and published/unlisted/public), ordered deterministically. Requires authentication. |
| GET | `/api/models/me/{slug}` | Read one owned model, including draft/private and published states; foreign/nonexistent → 404. |
| PATCH | `/api/models/me/{slug}` | Update editable metadata (title/description/category/license) on an owned model; requires CSRF; foreign/nonexistent → 404. |
| POST | `/api/models/me/{slug}/publish` | Publish an owned draft; requires title/description and a current primary 3D file, otherwise 409; requires CSRF; foreign/nonexistent → 404. |
| POST | `/api/models/me/{slug}/unpublish` | Return an owned published model to draft/private; requires CSRF; foreign/nonexistent → 404. |
| DELETE | `/api/models/me/{slug}` | Delete an owned model; requires CSRF; foreign/nonexistent → 404. |
| POST | `/api/auth/register` | Create account + single-use e-mail verification token; generic response; `503` without a configured sender. |
| POST | `/api/auth/login` | Verify credentials, create a new independent session, set opaque `HttpOnly` cookie; generic `401` for unknown/wrong password and `403` for an unverified account with no session. |
| POST | `/api/auth/logout` | Revoke current session, clear cookie; requires `X-CSRF-Token`. |
| GET | `/api/auth/session` | Return current session/user or `authenticated: false`; slides idle expiry. |
| POST | `/api/auth/password` | Change password with current password + CSRF; revokes every session and issues a fresh session for the current device. |
| POST | `/api/auth/password/forgot` | Generic reset request; single-use hashed token by e-mail; `503` without a sender. |
| POST | `/api/auth/password/reset` | Consume reset token, change password, revoke all sessions. |
| POST | `/api/auth/email/verify` | Consume verification token and mark the account verified. |

The public catalog API is read-only: owner lifecycle writes are added under `/api/models/me`, but there is still no upload/content-ownership endpoint for real files. There are no `storage_path` or `checksum` exposures and no fake file URL. Authentication is a separate surface; its routes and invariants are documented in `docs/SECURITY.md` and `docs/DATABASE.md` §1.7.

### 2.5 Current data model

Seven catalog tables plus `projects`, `project_assets` and four authentication tables: `authors`, `categories`, `licenses`, `models`, `model_files`, `collections`, `collection_models`, `projects`, `project_assets`, `users`, `sessions`, `auth_tokens`, `auth_audit_events`. The full current schema, constraints, indexes, seed and migration are in [`DATABASE.md`](DATABASE.md).

Key facts:

- `models` is one row per catalog item, including owner drafts. It has one `author_id`, one `category_id` (nullable), one `license_id` (nullable), a `thumbnail`, a `preview_file`, a nullable `owner_user_id`, a `status` (`draft`/`published`, default draft for new rows and backfilled published for legacy) and a constrained `visibility` (`private`/`public`/`unlisted`, default private for new rows and backfilled public for legacy). Public seed rows are published/public with NULL ownership; new models start draft/private.
- `model_files` is a one-to-many child of `models` (`ON DELETE CASCADE`), with `filename`, `format`, `size`, `storage_path` (legacy), opaque `storage_key`, `checksum` (SHA-256), `mime_type`, `purpose` (`preview`/`primary`/`source`/`thumbnail`), `is_current`, `superseded_at` and timestamps. `0007` added lifecycle metadata; `0008_model_files_storage` adds the opaque `storage_key`, a unique storage-key index, a partial unique index for one current primary per model, the per-user `quota_locks` table and a `model_files` sequence row. Uploads write bytes outside the web root and never use the client filename as a path. `model_files` is empty in the seed but is now writable through the PHASE 1.8B owner API.
- `project_assets` is metadata-only: one row per uploaded file attached to a project, with ownership through the project, a random two-level storage key, SHA-256, validated format/size/type and timestamps. File bytes live outside PostgreSQL in the configurable asset storage root. It is the first PHASE 1.5.2 schema addition and is empty until users upload.
- `collections` is a model-only many-to-many collection (`collection_models` with `position`); it has no owner, visibility, description of creator ownership or UI/API. It is empty in the seed.
- There is no `ProjectVersion`, `Component`, `BuildGuide`, `Discussion` or `ProductionSpecification` table; `projects` is a first-class owner/scoped entity with a first asset child table but no version/component/guide/discussion/production children.
- `authors` are seed entities with display name/description/profile image; the separate `users` table holds authentication records (hashed password, unique e-mail, audit-linked account). Migration `0004` adds nullable unique `authors.user_id` so one account owns at most one creator profile, and `projects.owner_user_id` links the owning account; `models.author_id` still points at a catalog author, which is not necessarily a user.
- Migration `0001_init` creates the seven catalog tables, indexes, foreign keys and the seed and has a `downgrade`; `0002_auth` creates the four authentication tables, `0003_sessions` renames the public session table to `sessions`, `0004_creators_projects` adds creator/project ownership, `0005_project_assets` adds `project_assets` and its `id_sequences` row, `0006_project_catalog` adds nullable project `category_id`/`license_id` foreign keys, indexes and an `updated_at` index, and `0007_model_ownership_lifecycle` adds model ownership/lifecycle columns, checks and indexes, backfills legacy models as published/public with NULL ownership, adds `model_files` MIME/purpose/current/superseded metadata and seeds `models=4`; `0008_model_files_storage` adds `storage_key`, unique storage-key and one-current-primary indexes, the `quota_locks` table, a `model_files` sequence row and keeps the schema reversible. All have `downgrade` steps. `alembic upgrade head` is `0008_model_files_storage`.
- Seed: 5 authors, 6 categories, 5 licenses, 4 models (`starter-robot-arm`, `desktop-calculator`, `smart-lock`, `modular-rack`); `model_files`, `collections` and `collection_models` are 0 in the seed. Owner-created model files are written by 1.8B.
- SQLite is used locally; PostgreSQL 17 in Docker. The migration uses Python-generated timestamps and explicit IDs for dialect compatibility.

### 2.6 Current frontend

- `/` is a server component with a native GET search form, a hero, featured models, category cards and feature cards. It shows real data only; no fake counts.
- `/explore` is dynamic, reads `q`/`category`/`page` plus `view=models|projects` and `content_type`, calls the API with `limit=12`, renders a responsive model/project card grid, a view toggle, pagination, empty/out-of-range/error states and preserves filters in the URL.
- `/models/[slug]` is a server component: media, the 3D block, title/description/category/author/license, a files table, license terms, metadata and a back link. It has a loading skeleton and shared not-found UI.
- `/projects/[slug]` is a server component that now also lists publicly accessible assets (`ProjectAssetGrid`) and exposes download/preview links; `/workspace/projects/[slug]/edit` is the owner asset manager (`ProjectAssetManager`): upload with metadata, edit display name/description, delete, and live GLB/image previews. Uploads and deletes go through `lib/client-api.ts` and the same-origin `/api/[...path]` proxy; metadata/ownership/CSRF remain backend-enforced.
- `/workspace` is a server dashboard with owner counts and recent projects; `/workspace/projects` and `/cs/workspace/projects` reuse `WorkspaceProjectsPage` for status/visibility filters, pagination and first-run/filtered/empty/error states. `/creator/[slug]` shows the public profile, published-only project count/grid and owner-only edit-profile action.
- `components/viewers/model-3d-block.tsx` / `model-3d-preview.tsx` use `@google/model-viewer` dynamically (`ssr:false`) when a URL exists. GLB assets upload and preview through that existing viewer; STL/3MF/3MF-adjacent files show a neutral placeholder because no converter/processor exists yet.
- `proxy.ts` publishes the active locale to the RSC tree and pre-checks `/models/:slug` against the API, rewriting missing models to `/404` with status 404; API failures pass through so the page can show its own error state.
- The UI is English by default with Czech at `/cs`. `lib/i18n` holds per-locale catalogs, path helpers, `Intl` date/number/file-size formatting, Czech CLDR pluralization, and metadata helpers. The layout reads `x-formnexa-locale` to set `<html lang>`; every page exports `pageMetadata(locale, path, ...)` with canonical and hreflang alternates. The language switcher preserves the current path and query. Only UI copy is localized; model metadata/content stays in its source language.
- The design system (`docs/DESIGN_SYSTEM.md`) defines the dark technical theme, type scale, spacing, components and states. The design system is not replaced in this work.

### 2.7 CI and verification

`.github/workflows/ci.yml` has four jobs: backend (SQLite tests), PostgreSQL 17 (full suite with `TEST_DATABASE_URL` plus migration tests), frontend (`npm ci`, tests, lint, typecheck, production build, homepage checks) and Docker (image build, PostgreSQL 17, health, 4 models). It uses dummy values and `permissions: contents: read`.

At the time of writing: backend **214 passed, 1 skipped** (215 collected) on SQLite; the full suite also runs in the PostgreSQL 17 job with `TEST_DATABASE_URL` set (local PostgreSQL 17: **215 passed**); frontend **88 passed** in 20 files. The current change set is verified by GitHub Actions run `48830634371`, recorded in `docs/PHASE_1.8B_REPORT.md`.

### 2.8 Current limits

- Authentication exists, but accounts are not yet attached to content-wide roles or collaborative permissions: one account owns at most one creator profile, and no collaborators/teams are supported.
- Catalog files: owner uploads are implemented for STL, 3MF and GLB with content-derived MIME/SHA-256, 50 MiB per-file and account quotas, bounded streaming and 3MF traversal/size checks; owner and published public/unlisted downloads/previews are served through the API. `preview3d.url` is populated for published models with a current GLB primary; `model_files` is empty in the seed. Still absent: thumbnail generation, 3D conversion, malware/virus scanning, signed URLs/S3 and a browser upload UI.
- Project versions, components/BOM, build guides, discussions or production specifications are not implemented; `projects` is a first-class owner/scoped entity with a first `project_assets` child table, but has no version/component/guide/discussion/production children.
- `collections` exists in the schema but is model-only, unowned, empty and not exposed by the API/UI.
- Search covers slug/title/description and category for models, and `q`/creator/category/content_type/sort for projects; there is no full-text ranking, license/file-type/creator facet, recommendation or cross-entity search. Project search reuses the public project API with an optional creator filter.
- UI copy is localized for English and Czech, but model and project content is not translated. There is no content-management/translation workflow yet.
- The API runs migrations in each replica via the entrypoint; for multiple replicas this should become a one-shot migration job.
- `models.visibility` is now constrained by `0007` (`private`/`public`/`unlisted`), as is `status`; new rows default to draft/private and legacy rows are backfilled published/public. The API still filters public listing/search to published/public and allows direct-URL access to published/unlisted, so the catalog enum is consistent with projects.
- Model ownership and file upload/storage are implemented for API drafts/publish/unpublish, but there is no Creator Studio upload UI, thumbnail generation or 3D conversion; model files can exist only after an owner upload.
- Meilisearch settings exist in `config.py` but are not wired into the application; search is database-backed.
- No production deployment, production load testing, monitoring stack or backups were performed.

### 2.9 PHASE 1.5.1 — creator identity and project ownership (implemented)

**Decision: extend `authors` rather than add a `creators` table.** `Author` is already the public-facing identity (`display_name`, models/relationships, timestamps). Migration `0004_creators_projects` adds nullable `slug` (unique where set), `website`, and `user_id` (unique, nullable) so one authenticated account owns at most one profile. Legacy authors keep `NULL` slug/`user_id` and continue to be referenced by `models.author_id`; no model, file or collection rows are repointed. A duplicate creator table would duplicate identity, drift public DTOs and complicate the existing model library.

`User.creator` is a one-to-one relationship; `Project.owner_user_id` is the private owner and `Project.creator_author_id` is the public creator. `upstream_project_id` is a nullable self-reference reserved for future forks/lineage; no fork endpoint or attribution logic exists yet.

**API implemented (base `/api`):**

- `POST /creators` create the authenticated user's profile; `PATCH /creators/me` update it; `GET /creators/{slug}` public profile. A second profile for the same account returns a conflict/409. Public responses contain only slug, display name, biography/profile image, website and timestamps — no email, user id or session data.
- `POST /projects` creates a private draft (status `draft`, visibility `private`); `visibility` is rejected in the create body (`extra_forbidden`). `GET /projects` lists the authenticated user's projects; `GET/PATCH/DELETE /projects/me/{slug}`, `POST /projects/me/{slug}/publish` and `/unpublish` are owner-scoped. `GET /projects/{slug}` and `GET /projects?creator=&q=&limit=&offset=` are public.
- Mutations require a valid session plus `X-CSRF-Token`; reads require only a session where they are user-scoped. Ownership is enforced in the SQL query (`owner_user_id = session user`), never from a client-supplied account/creator id. A foreign or non-existent project returns `404` to avoid leaking existence; missing/invalid sessions return `401`; invalid input returns `422`; duplicate slugs/creators return `409`.
- New projects default to private/draft. The public listing filter is `status = 'published' AND visibility IN ('public','unlisted')`. Private and draft projects are absent from public lists and public detail returns `404`; a published `unlisted` project is reachable by direct URL but excluded from listing/search, per the documented policy.
- Public response DTOs (`CreatorPublic`, `ProjectSummary`, `ProjectDetail`) do not include email, user id, session id, CSRF token or internal storage data.

**Frontend implemented:** `/creator/[slug]` public profile, `/creator/edit` profile editing, `/workspace` my projects, `/workspace/projects/new`, `/workspace/projects/[slug]/edit`, `/projects` public discovery, `/projects/[slug]` public detail, and their `/cs` mirrors. Server components read session data through `lib/server-api.ts`; interactive forms/actions use `lib/client-api.ts` and the same-origin `/api/[...path]` proxy. Creator/project user-generated text is data, not translated; only interface copy is EN/CS. Empty states, draft/private/unlisted/public badges and publish/unpublish/delete actions are wired.

**Tests/verification:** backend includes ownership (foreign account gets 404 on edit/delete), cross-account `/projects/me` isolation, unauthenticated access, private draft isolation, unlisted hidden-from-listing-but-direct-access, publish/unpublish transitions, slug uniqueness, public-list filtering and migration upgrade/downgrade. The full suite is green locally and in the GitHub Actions run recorded in `REPORT.md`; frontend build/typecheck/lint/tests pass. Uploads, full Creator Studio, fork endpoints, collaborators/teams and any marketplace/manufacturing work remain outside PHASE 1.5.1 and were implemented (or are scoped) in PHASE 1.5.2.

---

### 2.10 PHASE 1.5.2 — project asset upload and delivery (implemented)

**Scope:** metadata-only project assets (`ProjectAsset`) attached to an existing project, with local filesystem storage outside the web root. Supported types: STL (ASCII/binary), 3MF, GLB, JPEG, PNG and WebP. SVG, executables, archives other than 3MF, other extensions and arbitrary Content-Type values are rejected. 3MF is inspected as a ZIP (PK signature, content types, no traversal, a `.model` member) but is not extracted. No ZIP/3MF extraction, PCB/firmware editing, marketplace, payments or collaborators are included.

**API implemented (base `/api`):**

- `GET /projects/me/{slug}/assets` — owner list; returns only metadata plus safe `download_url` and optional `preview_url`.
- `POST /projects/me/{slug}/assets` — owner upload with `X-CSRF-Token`; multipart `file` plus optional `display_name`, `description`, `sort_order`; returns the created asset.
- `PATCH /projects/me/{slug}/assets/{id}` — owner metadata update (`display_name`, `description`, `sort_order`).
- `DELETE /projects/me/{slug}/assets/{id}` — owner delete; removes the blob after commit.
- `GET /projects/{slug}/assets` — public list for a published public/unlisted project; includes only assets whose current project status/visibility allows delivery.
- `GET /assets/{id}/download` and `GET /assets/{id}/preview` — public direct delivery; re-checks the project and asset on every request and returns 404 for private/draft/unpublished/unlisted-without-direct-project access. Unlisted assets are reachable only through their direct project URL, never public discovery.

**Storage:** `LocalAssetStorage` validates keys, resolves paths inside the configured root, writes temporary files and atomically renames them, then fsyncs. Keys are random two-level paths, never derived from client filenames or paths. Uploads are capped at `FORMNEXA_ASSET_MAX_FILE_BYTES` (default 50 MiB); an account total is capped by `FORMNEXA_ASSET_MAX_ACCOUNT_BYTES` (default 1 GiB). Configuration also has `FORMNEXA_ASSET_STORAGE_ROOT` (default `storage/assets`). Files are outside PostgreSQL and outside the web root.

**Validation/security:** extension allowlist plus magic-byte sniffing (JPEG/PNG/WebP), ASCII/binary STL triangle sanity, GLB JSON/accessor chunk validation, and 3MF ZIP inspection. Declared MIME types are not trusted. The database stores filename, display name, description, format/type, MIME, size, SHA-256, storage key and sort order — never file bytes. Public DTOs expose only display/download/preview URLs, not storage keys or filesystem paths. Every mutation requires authentication and CSRF; ownership is enforced server-side and cross-account access returns 404. Deleting an asset/project removes its blob (best-effort after commit; an orphaned blob is never served). The migration `0005_project_assets` creates the table with a unique storage key, length/size/checksum constraints, indexes and an `id_sequences` row.

**Frontend:** `/workspace/projects/[slug]/edit` includes `ProjectAssetManager` (upload with metadata, edit display name/description, delete, live GLB/image preview); `/projects/[slug]` includes `ProjectAssetGrid` for publicly accessible assets. English/Czech catalogs cover the new UI and keep identical key sets. `lib/client-api.ts` and `lib/server-api.ts` gained typed asset helpers.

**Tests/verification:** `tests/test_project_assets.py` has 16 tests covering valid formats/checksums/duplicates, rejection of wrong extension/content/SVG/executable/gzip, empty/oversized files, auth/CSRF, cross-account 404s, private/draft isolation, unlisted semantics, GLB preview versus STL 404, storage cleanup on asset/project delete, account quota, metadata ordering, path traversal/3MF-entry rejection, metadata-only database assertions and the Alembic roundtrip. The full backend suite is green locally (162 passed, 1 skipped of 163); PostgreSQL 17 runs the full suite through `TEST_DATABASE_URL`; frontend lint/typecheck/build/tests pass.

**Tests/verification:** `tests/test_project_assets.py` has 16 tests covering valid formats/checksums/duplicates, rejection of wrong extension/content/SVG/executable/gzip, empty/oversized files, auth/CSRF, cross-account 404s, private/draft isolation, unlisted semantics, GLB preview versus STL 404, storage cleanup on asset/project delete, account quota, metadata ordering, path traversal/3MF-entry rejection, metadata-only database assertions and the Alembic roundtrip. The full backend suite is green locally (167 passed, 1 skipped of 168 after PHASE 1.6 tests); PostgreSQL 17 runs the full suite through `TEST_DATABASE_URL`; frontend lint/typecheck/build/tests pass.

---

### 2.11 PHASE 1.6 — Project Experience & Creator Workspace (implemented)

**Scope:** finish the agreed experience around existing data and contracts; no new domain entities or API contracts were required for PHASE 1.6. One additive migration, `0006_project_catalog`, adds nullable project `category_id`/`license_id` foreign keys, indexes and an `updated_at` index so the project form can assign catalog metadata and the workspace/discovery can sort by recency. New UI exists for workspace filtering/status/visibility, project detail enhancement, public creator portfolios and a dual model/project Explore. The strict scope excludes PCB/firmware, BOM/components, marketplace/payments, AI Studio, manufacturing, follow/followers, comments/discussions and versioning/forking; none are implemented.

**API implemented (base `/api`):** no new PHASE 1.6 endpoints. The phase relies on the existing owner/project/creator routes: `GET /projects/me?status&visibility`, `GET/PATCH/DELETE /projects/me/{slug}`, `POST /projects/me/{slug}/publish|/unpublish`, asset routes from PHASE 1.5.2, `GET /projects` with `q&creator&category&content_type&sort&limit&offset`, `GET /projects/{slug}`, `GET /projects/{slug}/assets`, `GET /creators/{slug}` and `GET /creators/{slug}/projects`. Public project listing/detail/assets still require `status='published' AND visibility IN ('public','unlisted')`; private/draft projects are absent and return 404; unlisted is hidden from discovery but reachable by direct URL. Public DTOs never include email, internal user id, sessions, storage keys or private asset metadata. Client-supplied user ids are not trusted; ownership remains SQL-scoped to the session.

**Frontend:** `/workspace/projects` and `/cs/workspace/projects` reuse `WorkspaceProjectsPage` (status/visibility pills, real `fetchMyProjects`, owned `ProjectCard`s, pagination preserving filters, first-run/filtered/empty/error states). `/workspace` dashboard keeps counts and recent owned projects. `/projects/[slug]` adds the creator block, sticky section navigation, status/visibility badges, metadata, owner `ProjectActions`, `ProjectAssetGrid`, downloadable file table and empty/404 states; asset previews are only rendered for GLB/image formats, with no fake preview for unsupported formats. `/creator/[slug]` shows `CreatorProfile` plus a published-only project count and grid (12 per page) with owner-only `EditableProfile` edit action; public DTOs remain the seven-field profile contract. `/explore` is a unified discovery page with a `view=models|projects` URL state: models use `fetchModels`, projects use `fetchPublicProjects`, and both preserve `q`, category, `content_type`, `view`, `sort` and pagination in links. `/projects` keeps its project-only role and adds content-type pills (`3d_model`/`image`/`mixed`/`none`) that reset pagination when changed. `/explore` and `/projects` are linked with back/browse links; `/projects/[slug]` and `/creator/[slug]` link to Explore/workspace as appropriate. All new copy is in the EN and CS dictionaries (including `nav.projects`), and both locales route to the same workspace/Explore components with locale-specific server data.

**Data/security:** no new tables or API contracts; `0006_project_catalog` adds nullable project category/license foreign keys, indexes and an `updated_at` index. Existing project/asset ownership and visibility rules are unchanged; public creator projects come only from `list_creator_public_projects` and public creator DTOs expose only safe fields. The backend test `test_public_creator_profile_and_project_listing_are_isolated` creates public/unlisted/public-private/draft projects and asserts the public profile key set, no email/user id, total 1 and only the public project in both creator and project listings, with search isolation for private/draft projects and 404 for unknown creators. Tests cover workspace filter persistence/empty/error, Explore project view/content types/empty/error, `/projects` content-type filtering, creator/project isolation, and existing detail/asset visibility.

**Limitations:** `/projects` remains project-only while `/explore` offers both views (the two are linked but not merged into one route); there is still no unified Create studio, model/library upload, full Creator Studio, recommendations/ratings/follows or content translation. Workspace error/empty states are UI-only; ownership remains backend-enforced. PostgreSQL 17, Docker build/health and production build are verified by CI.

### 2.12 PHASE 1.8A — model ownership & lifecycle API (implemented)

**Scope:** turn the metadata-only catalog into an owner-aware model lifecycle without uploads. Migration `0007_model_ownership_lifecycle` is additive and reversible: nullable `models.owner_user_id` (FK users CASCADE), `models.status` (`draft`/`published`) and `models.visibility` (`private`/`public`/`unlisted`) with checks/indexes, `model_files.mime_type`/`purpose`/`is_current`/`superseded_at` with a purpose check and current/superseded consistency check, indexes for owner/status/visibility/purpose, a backfill of all legacy models as published/public with NULL ownership, and a `models=4` sequence row. `model_files` gets no speculative versioning/scan state. Public seed rows remain published/public and untouched; new rows default draft/private.

**API implemented (base `/api`):** `POST /api/models/me`, `GET /api/models/me` (with `q`, `status`, `visibility`, `category`, `limit` and `offset`), `GET/PATCH/DELETE /api/models/me/{slug}`, `POST /api/models/me/{slug}/publish`, `POST /api/models/me/{slug}/unpublish`. Mutations require a verified session and `X-CSRF-Token`; ownership is taken from the session and included in the SQL predicate, so foreign/nonexistent models return 404. A valid Creator profile is required to create. New models are draft/private. Publish requires title/description and a current primary 3D file; otherwise 409. Unpublish returns an owned published model to draft/private. Public listing/search filters `status='published' AND visibility='public'`; public detail accepts published public/unlisted; drafts/private and foreign models return 404. Public DTOs omit owner ids, storage paths and checksums; owner DTOs may include lifecycle/ownership fields needed by the UI.

**Tests:** `tests/test_model_ownership.py` adds 17 tests covering anonymous creation, non-Creator rejection, Creator draft creation/list/read/update, cross-owner read/update/delete 404, forged owner IDs, draft/private leakage through public listing/detail, published/public visibility, unlisted direct access but listing exclusion, unpublish, incomplete publish 409, owner delete, legacy seed immutability/public access, public DTO isolation and owner-list query/category filtering. `test_migrations.py` adds SQLite/PG downgrade/re-upgrade and backfill/current checks; `test_project_assets.py` keeps the legacy asset tests green. Full backend: **185 passed, 1 skipped** (186 collected) on SQLite and **186 passed** on PostgreSQL 17 locally; frontend **88 passed**. The Docker image builds and is healthy against PostgreSQL 17 with 4 public models and `/api/models/me` → 401 anonymously. Full CI run ID/results are recorded in `docs/PHASE_1.8A_REPORT.md` after push.

**Data/security:** ownership is not a client-supplied field; create binds the session user, update/delete/publish use a session-owned predicate, and public DTOs use an explicit allowlist. The owner endpoints are separate from public routes, so a draft cannot be reached by guessing its slug. No upload endpoint or fake primary file exists; publish refuses incomplete models, so the phase prepares 1.8B without faking readiness.

**Limitations:** no Creator Studio UI, model/file upload, thumbnail/3D serving, scanning, signed URLs, or model library versioning; `model_files` remains empty in the seed. Legacy models remain curated NULL-owned public entries and cannot be modified by ordinary users. Roles/collaborators and full authorization remain proposed.

---

### 2.13 PHASE 1.8B — model file upload & storage API (implemented)

**Scope:** add safe owner upload, storage, listing, deletion and owner/public delivery for real STL/3MF/GLB model files without replacing the ProjectAsset layer. Migration `0008_model_files_storage` adds `model_files.storage_key` (opaque, unique), a unique storage-key index, a partial unique index enforcing at most one current primary per model, the `quota_locks` per-user row and a `model_files` sequence row. The upload service streams the request to a random server-side key in bounded chunks, enforces the per-file cap while reading, validates magic/content-derived format and MIME, computes SHA-256/size, checks the account quota under a per-user lock and the model row lock, then inserts the row in one transaction. Primary replacement marks the old row superseded before inserting the new row; any failure rolls back the database and removes the new blob. Deleting the current primary demotes the model to draft/private; deleting another purpose leaves the model state unchanged. Public delivery is re-authorized per request: published public/unlisted only; owner delivery works for any purpose/visibility; foreign/missing IDs return 404. Public DTOs expose filename, format, size, MIME, purpose/current flags, download/preview URLs and timestamps but never storage keys, paths, checksums or internal ids beyond the public file id.

**API implemented (base `/api`):**
- `POST /api/models/me/{slug}/files?purpose=primary|source|preview` — owner + Creator + CSRF; content-type ignored in favor of validated content; 201 with the file list.
- `GET /api/models/me/{slug}/files` — owner list including superseded files and their current/superseded state.
- `DELETE /api/models/me/{slug}/files/{file_id}` — owner delete; 204; deleting the current primary demotes the model to draft/private and deletes the blob; deleting source/preview leaves the model state.
- `GET /api/models/{slug}/files/{file_id}/download` — public for published public/unlisted, owner for any owned model; 404 otherwise; correct MIME and safe `Content-Disposition`.
- `GET /api/models/{slug}/files/{file_id}/preview` — GLB only; owner or public for published public/unlisted; 404 otherwise.

**Validation/security:** filename is sanitized and traversal rejected; storage keys are random and opaque; the client filename never forms a path; MIME/format are derived from magic/content; STL/GLB/3MF parsers reject malformed bytes; 3MF is parsed in memory without extraction, with traversal, total-uncompressed (200 MiB) and model-XML (16 MiB) limits; quotas are enforced before and after the write under a per-user lock; database rollback removes the new blob and leaves the old primary/current state intact when the commit fails. No malware scanning is claimed or implemented; this is explicitly a limitation.

**Tests:** `tests/test_model_files.py` adds 24 tests covering all formats, fake MIME/content, traversal filename, size limit during streaming, sequential quota and concurrent quota/primary races, one-current-primary, primary swap, rollback/blob cleanup, delete last primary/draft/public revocation, publish without primary, each supported format, public DTO isolation, unlisted vs private/draft, source/preview semantics, non-primary deletion, invalid legacy primary format, 3MF traversal and compressed/model-XML limits, and commit-failure atomicity. `tests/test_migrations.py` was extended for 0008 and PostgreSQL; `tests/test_project_assets.py` keeps the legacy asset suite green. Full backend: **214 passed, 1 skipped** (215 collected) on SQLite; local PostgreSQL 17 full suite was run separately. Frontend: **88 passed** in 20 files. Docker/CI results are recorded in `docs/PHASE_1.8B_REPORT.md` after push.

**Data/security:** ownership and Creator status come from the session, not the request; owner file routes use a SQL predicate on `Model.owner_user_id`; public routes re-check model status/visibility and file ownership on every request. Public DTOs are allowlisted and omit storage keys/paths/checksums; unauthorized public access returns 404. The storage root is outside the web root; new blobs use random keys. Quotas are per account and shared with ProjectAsset bytes, so a model upload can fail closed when the account is full.

**Limitations:** no Creator Studio upload UI, thumbnail generation, 3D conversion, malware scanning, signed URLs/S3, versioning beyond primary replacement, or browser E2E. Legacy `storage_path` rows are not migrated to `storage_key`; they remain metadata-only/legacy and are not served by the new routes. Unlisted direct URL remains a policy, not leak protection. Local verification only; no production deployment/load/backup drill.

---

## 3. Target architecture (remaining sections proposed)

### 3.1 Design principles

1. **Project is the aggregate/root.** A project is the thing users create, discover, discuss and eventually manufacture. Assets, versions, components and guides hang off it. A file is not the product.
2. **Asset-centric, not file-centric.** A project can contain a 3D model, a PCB, firmware, a BOM, a guide, images and a production specification. Asset types are first-class; files are attachments to assets.
3. **Optional capabilities.** A project must be valid with one 3D asset. PCB, firmware, BOM, guide and production fields are optional and revealed progressively.
4. **Explicit, version-aware relationships.** Connections are data, not notes. Firmware points to a hardware revision; a BOM points to a PCB revision; a guide points to a project version.
5. **Extensible without premature complexity.** Add an asset type or capability through a registry and module boundary, not a new top-level project table or a microservice.
6. **Modular monolith.** Start with one deployable application and clear internal modules. Split into services only when a real need (isolation, scaling, team boundary, workload) justifies it.
7. **API-first contracts.** Define public contracts and authorization before building UI. Keep public responses free of internal storage paths.
8. **Progressive disclosure in product and architecture.** Simple projects stay simple; advanced capabilities appear when relevant.
9. **Safe by default.** Authentication/authorization, upload validation, safe storage, rate limiting and privacy are designed in, not bolted on.
10. **Documentation matches code.** Implemented, proposed and vision must remain visibly separate.

### 3.2 Modules and boundaries

The target can be a **modular monolith** with these internal modules. The boundaries are domain boundaries, not a mandate for separate deployments:

- **Identity & access** (authentication implemented): e-mail/password accounts, hashed opaque sessions/tokens, CSRF, rate limits and audit; roles, creator profiles, permissions and authorization remain to be designed.
- **Catalog & discovery** (current foundation, expanded): projects, assets, categories/tags, search, filters, recommendations, public visibility.
- **Project lifecycle** (proposed): drafts, review, publishing, archiving, versions, rollbacks, permissions.
- **Asset & media processing** (partially implemented): project uploads with format validation, quotas and local storage; virus scanning, thumbnails, 3D conversion and streaming processing remain future work.
- **Components & BOM** (future): component catalog, project component links, structured BOM, datasheets, lifecycle/substitutes.
- **Learning & community** (future): build guides/tutorials, discussions/Q&A, feedback, collections/bookmarks, remixes/lineage, moderation.
- **Creator workspace** (future): drafts, published items, asset/version management, analytics, collaboration.
- **Marketplace** (future, separate): listings, pricing, payments, payouts, licensing enforcement, disputes.
- **Manufacturing** (future, separate): production specifications, quotes, partners, fulfillment. It should not be a core catalog module.

Heavy work (media processing, 3D conversion, search indexing, virus scanning) can use an async worker/queue **when needed**. A simple background job table or a managed queue is enough at first; do not introduce a distributed message bus for a small catalog.

### 3.3 Universal domain model

The following is a proposed conceptual model. It is not the current schema. “Current” indicates whether a close equivalent exists now.

| Entity | Purpose | Key relationships | Current? |
|---|---|---|---|
| **Creator** | Public identity of a person or organization that owns/publishes work. May be linked to an account later. | 1—N Projects; 1—N uploaded assets/versions; optional 1—1 account. | Partial: `authors` is a seed author label, not an account/profile. |
| **Project** | The central entity: a complete DIY build or discoverable item, from one printed part to a full electronic/mechanical system. | 1—N Versions; 1—N Assets; 1—N Components links; 1—N Guides; 1—N Discussions; 1—N Production specs (future); N—1 Creator; N—1 default License; N—1 Category. | Partial: `models` is project-like but one asset per row and lacks versions/optional sections. |
| **ProjectVersion** | An immutable release snapshot: version number/label, status, changelog, release date, parent/child, and the asset manifest it describes. | N—1 Project; 1—N asset manifest entries; 1—N guides/discussions/production specs tied to it. | None. |
| **ProjectAsset** | A typed technical or media asset inside a project: 3D model, CAD, PCB, firmware, source, document, datasheet, BOM, build guide, image, video, etc. | N—1 Project; N—1 AssetType; 1—N AssetFiles; optional N—1 License override; optional current version; optional remix origin. | Implemented for 3D models and images: metadata-only rows, SHA-256, format/size/type validation and local storage. No AssetType registry, per-file purpose/scan status, versions or license overrides yet. |
| **AssetType** | Registry of asset kinds: code, display names, accepted formats/MIME, required/optional metadata schema, preview/manufacturable flags. | 1—N ProjectAssets. | None. |
| **AssetFile** | Binary attachment metadata: asset, purpose (primary/preview/source/build/datasheet), filename, MIME, size, SHA-256, storage key, scan status, visibility. | N—1 ProjectAsset; optional N—1 License. | Partial: `model_files` has filename/format/size/storage_path/checksum but no asset type/purpose/scan status. |
| **Component** | Catalog entry for a physical/electronic part: manufacturer, part number, description, specs, datasheet link, lifecycle, media. | 1—N ProjectComponent links; optional N—N datasheets/assets. | None. |
| **ProjectComponent** | Links a project/version to a component with role, quantity, unit, notes and optional substitutes. | N—1 Project/Version; N—1 Component. | None. |
| **BuildGuide / BuildStep** | Ordered instructions for a project/version: title, tools, time, skill, safety, media, steps. | N—1 Project/Version; 1—N BuildStep. | None. |
| **Discussion** | Comments, questions, answers, feedback/reviews on a project/version, with threading and moderation status. | N—1 Project/Version; N—1 Author/Creator; optional parent comment. | None. |
| **License** | Canonical license terms: code/name, commercial use, modification, attribution, share-alike, source URL, compatibility metadata. | N—1 Project default; optional N—1 ProjectAsset override; referenced by marketplace/remix rules. | Partial: `licenses` has five seed rows and basic flags, but no compatibility/marketplace metadata. |
| **Category / Tag** | Discovery taxonomy: hierarchical categories and free/structured tags. | 1—N Projects/Assets; categories can be self-referential. | Partial: `categories` is hierarchical but only seed/top-level use; no tags. |
| **Collection / Bookmark** | A creator/user collection of projects (curated or personal), with visibility and item order. | N—1 Owner; N—M Projects. | Partial: `collections` exists but is model-only, unowned, empty, no API/UI. |
| **ProductionSpecification** | Optional manufacturing data: process, material, quantities, tolerances, finishes, file requirements, compliance, partner constraints. | N—1 Project/Version; optional N—1 Partner/Process. | None. Deliberately separate from the core library. |
| **Lineage / Remix** | Explicit parent/child relationship between projects, versions or assets, with license compatibility and attribution. | Self-references on Project/Version/Asset; N—1 License compatibility. | None. |
| **Localization** | UI message catalogs and optional content translations, separate from the UI locale. | N—1 Locale/message keys; optional content translations per project field. | None. |

A small project has one Creator, one Project, one ProjectVersion (or a draft plus a release), one ProjectAsset (3D model), one or two AssetFiles, one default License and one Category. A complete project adds PCB/firmware/components/guide/media/production assets and multiple versions. The same model must support both without special cases.

### 3.4 Relationships and worked examples

```text
Creator 1──N Project 1──N ProjectVersion 1──N ProjectVersionAsset
                        │                   │
                        ├──N ProjectAsset ──N AssetFile
                        │        └──N AssetType
                        ├──N ProjectComponent N──1 Component
                        ├──N BuildGuide 1──N BuildStep
                        ├──N Discussion
                        ├──N Project (remix parent/child)
                        └──0..1 ProductionSpecification (future)

Project 1──1 License (default)      ProjectAsset N──1 License (optional override)
Project N──M Category/Tag
```

**Example 1 — minimal project.** “Walnut phone stand”: Creator A, one Category, CC BY license, one ProjectAsset of type `3d_model` with an STL and a 3MF file and a preview image. No PCB, firmware, BOM, guide or production spec. This is a complete, valid project.

**Example 2 — smart lock.** A project contains:

- a PCB asset with schematic, layout, Gerbers and a board 3D model;
- a firmware asset with source, build configuration, target and binary, linked to hardware revision B;
- an enclosure asset (STL/STEP) linked to the same PCB/mechanical interface;
- a BOM, both structured and as a source file, linked to PCB revision B;
- datasheet assets for the BLE module and the motor, linked to their component catalog entries;
- a build guide with steps, tools, safety notes and media, tied to project version 1.2;
- images/renders and a short video;
- optionally, a production specification for a future manufacturing run.

The viewer can move from the project to the PCB, from the PCB to the firmware/hardware revision, from the BOM to components/datasheets, and from the guide to version 1.2. Nothing forces the user to see all of it at once.

**Example 3 — enclosure linked to PCB.** Both assets are in the same project and version. The enclosure carries mechanical interface metadata (mounting points, connector positions, tolerances); the PCB carries revision/compatibility metadata. If the PCB revision changes, a new project version (or an explicit compatibility check) makes the relationship visible. The platform can warn “enclosure validated for rev B; PCB is rev C” without pretending to perform full CAD/EDA analysis.

**Example 4 — datasheet → component → BOM.** The component catalog entry for a BLE module has a datasheet asset. A project BOM references that component. The project page can show “datasheets for parts in this BOM” and a buyer/learner can inspect the exact part chosen, not just a generic category.

**Example 5 — guide → version.** A build guide belongs to a project/version, not to a permanent global page. If the project changes, the old guide remains attached to the old version; a new guide or an update can be published for the new version. Learn content can surface the guide without detaching it from its build.

### 3.5 Asset types and extensibility

An **AssetType registry** is the main extension point:

- stable machine code (`3d_model`, `cad`, `pcb`, `schematic`, `firmware`, `source_code`, `document`, `datasheet`, `bom`, `build_guide`, `image`, `video`, …);
- display names/localized labels;
- accepted MIME types/extensions and size limits;
- required/optional metadata schema (for example, units, material, process, board revision, firmware target);
- capabilities: previewable, manufacturable, printable, executable, source-only;
- optional validation rules and UI hints.

Type-specific data should be explicit where it is queried or validated, and flexible where it is genuinely format-specific. A practical approach is a small set of core columns plus optional type-specific tables/columns or a validated JSON metadata field, with JSON Schema validation on write. Avoid a single giant nullable “data” column and avoid an entity-attribute-value table for every attribute; both make search, integrity and UX harder.

Adding a new asset type should not require a new `projects` table or a new service. It may require:

1. an `AssetType` registry entry;
2. a metadata schema and validation rules;
3. optional type-specific storage/query support;
4. upload/format handling and preview/manufacturing capabilities;
5. UI/API support for the new type.

PCB, firmware and manufacturing capabilities are modules that plug into `ProjectAsset` / `ProductionSpecification`; they are not separate top-level “projects” with different semantics.

### 3.6 Versions and publishing

A **Project** is the living thing; a **ProjectVersion** is a releasable snapshot.

- Project lifecycle: draft → in review → published → archived/retired (and rejected if a review workflow exists).
- Version lifecycle: draft → released → deprecated/archived. Released versions should be treated as immutable snapshots; edits create a new version/draft.
- A released version includes an asset manifest: which assets, in what order/role, with the file checksums that were published. If a file is replaced, the manifest/checksum changes and the release is a new version.
- Publishing validation should check required fields per asset type, license presence, file integrity and user permissions. It should not require optional sections.
- Changelogs and release notes explain what changed; deprecation/rollback let a creator withdraw or point to a previous version without deleting history.
- Soft delete/archive is preferable to hard delete for published content, subject to legal/privacy requirements. Hard delete of files/data needs an explicit policy.

The exact storage of the version manifest (a join table versus nullable version links on assets) is an implementation detail. The important contract is: **a released version is a consistent, inspectable snapshot; the project can continue to evolve without rewriting history.**

### 3.7 API boundaries

Current endpoints are in section 2.4. The target should keep a clear, versioned API surface. Illustrative (not implemented) endpoints:

- `GET /api/v1/projects` — list/filter/search projects.
- `GET /api/v1/projects/{slug}` — project detail with optional sections/asset summaries.
- `GET /api/v1/projects/{slug}/assets` — asset list/detail for a project/version.
- `POST /api/v1/projects`, `PATCH /api/v1/projects/{id}`, `POST /api/v1/projects/{id}/publish` — creator workflows (authorized).
- `GET /api/v1/project-versions`, `POST /api/v1/projects/{id}/versions` — version/publish workflow.
- `POST /api/v1/uploads` — initiate/complete an upload with validation and a safe storage key.
- `GET /api/v1/components`, `GET /api/v1/components/{id}` — component catalog.
- `GET /api/v1/build-guides`, `GET /api/v1/discussions` — learning/community content.
- `GET /api/v1/me/workspace` — creator workspace (authorized).

These are illustrative, not a promised contract. Design rules:

- REST/JSON is sufficient for the foreseeable future; avoid GraphQL/GraphQL-like complexity unless a concrete need appears.
- Version the public API (`/api/v1`); keep backward compatibility during migrations.
- Public responses must not include storage paths, internal checksums or private metadata. File access uses signed URLs or an authorized proxy.
- Pagination, consistent error shapes, idempotency keys for uploads/publishing, and explicit 401/403/404 semantics.
- Authorization is enforced server-side and scoped to the resource, not trusted from the client.
- Uploads should be separate from document edits: validate, store, scan, then attach a file to an asset; never trust a client-supplied path or MIME type alone.

The modular monolith can expose internal module interfaces (function/service calls) without an external network boundary. A queue/worker is justified for slow/retryable work, not for simple CRUD.

### 3.8 Frontend and UX architecture

- **Next.js App Router** with server components for data fetching and rendering; client components for interactive pieces (mobile nav, forms, 3D viewer, upload progress). Keep the internal API URL server-side.
- **Explore as the discovery center**, not a maze of technical top-level sections. Categories/facets live inside discovery. Create is a unified entry point; My Workspace is personal; Community and Learn are destinations, not competing top-level catalogs.
- **Progressive disclosure:** simple project creation first; advanced asset types, versions, components and production options behind clear affordances. A beginner should not see PCB/firmware fields unless they choose that path.
- **Design system:** retain and develop the dark technical identity, typography, spacing, components, motion and accessibility rules in `docs/DESIGN_SYSTEM.md`. Do not copy Printables/Thingiverse/GitHub/Tinkercad.
- **3D experience:** current `@google/model-viewer` slot is sufficient for a preview when a real file exists. A future 3D Studio is a separate creation surface, embedded/linked from a project, not a replacement for the library page.
- **i18n:** locale-aware URLs, message catalogs, `Intl` for dates/numbers/currency, pluralization, `<html lang>`, language switcher, SEO/hreflang, RTL later. **UI language vs content language** must be separate: a user’s interface language need not equal the language of a project. The implemented pass covers English and Czech UI strings, `/cs` routing, catalogs, metadata alternates and Czech pluralization; model content remains source-language and needs a future content/translation workflow.
- **Performance/accessibility:** server-rendered where possible, lazy 3D/heavy media, explicit loading/error/empty states, reduced-motion support, keyboard/focus/contrast targets, responsive layouts.
- **No fake data:** empty states should say what is missing and what to do next; no placeholder counts or invented URLs.

### 3.9 Data storage, search and processing

- **Metadata:** PostgreSQL is the system of record for relational data (projects, assets, versions, components, users, etc.). SQLite is a local development fallback.
- **Binary files:** object storage (or a controlled filesystem in single-node deployments) for uploaded binaries, separate from the database. PHASE 1.5.2 uses a controlled local filesystem outside the web root for `project_assets`; the `AssetStorage` boundary leaves room for an S3-compatible backend later. Store a storage key/checksum in the database; expose a proxy/safe URL. Never expose raw server paths. Quotas, retention and deletion policies apply.
- **Search:** start with database search/filtering and add a dedicated index (Meilisearch is already present as config but is not wired) when the catalog/complexity justifies it. Keep the index rebuildable from source data; do not make the index the source of truth. Pagination can use offset for small catalogs and keyset/cursor for large or frequently changing ones.
- **Processing worker:** thumbnails, image optimization, 3D validation/conversion, virus scanning, search indexing, exports. Jobs need idempotency, retries, timeouts and a dead-letter/observability story. Do not run heavy work synchronously in the request path.
- **Caching:** CDN for public static/media; short-TTL caching for API responses where appropriate; invalidate on publish/version changes. Do not cache private/draft content incorrectly.
- **Backups/recovery:** database backups, object-storage durability, restore drills. This is especially important once user content exists.

### 3.10 Security, privacy and rights

- **Authentication/authorization:** accounts and sessions/token strategy (chosen deliberately), password hashing, expiry, secure cookies/CSRF for cookie sessions, rate limiting, account protection, audit events. Authorization checks ownership/roles on every write and on private reads. No write endpoint before these controls.
- **Uploads:** allowed MIME/content sniffing, size limits, per-user quotas, malware scanning/quarantine, safe storage, controlled serving, revocation. Never trust filenames/paths from the client.
- **Files:** checksums, scan status, signed URLs/expiry, access control, deletion/retention. Public assets can use a CDN; private assets require authorization.
- **Privacy:** data minimization, consent where required, export/deletion, privacy policy, regional requirements. Creator profiles and location/shipping data should be optional and purpose-limited.
- **Rights:** license metadata per project/asset, attribution, commercial-use/modification/share-alike terms, remix compatibility, takedown/IP enforcement, marketplace licensing later. A purchase or upload should not silently grant more rights than stated.
- **Community safety:** reporting, moderation, trust/safety, abuse/spam prevention, clear policies. This is a product and operational capability, not only a UI feature.
- **Operations:** secrets management, dependency scanning, security headers, request IDs, structured logs, alerting, backup/restore testing. The current production guards cover secrets/CORS/password rules; they are not a substitute for auth/authorization once writes exist.

### 3.11 Deployment and operations

- **Modular monolith:** web app + API + (later) worker + object storage + PostgreSQL. Start with one API deployment and one worker deployment only if processing is real. Separate services per domain are not justified by the current scale.
- **Migrations:** one-shot migration job with a lock, not `alembic upgrade head` in every replica. Additive, backward-compatible migrations first; expand/contract for breaking changes. Test on SQLite and PostgreSQL; back up before destructive changes.
- **CI:** keep backend/frontend/Docker jobs; add checks for new API contracts, migrations (both databases), upload/authorization tests and accessibility/performance budgets as the product grows.
- **Observability:** health/readiness, structured logs with request IDs, metrics (latency/errors/queue), traces for key flows, alerting, audit logs for security/publish/moderation events.
- **Scaling:** cache/read replicas/object storage/CDN as needed; the domain boundaries should make it possible to isolate a hot path (e.g. media processing or search) later without rewriting the domain.

### 3.12 Current vs target mapping

| Current | Target | Change |
|---|---|---|
| `authors` (seed labels) | `creators` (+ accounts/roles later) | Profile/ownership model; accounts are a separate identity concern. |
| `models` (one row per catalog item, owner-aware drafts with PHASE 1.8B file uploads) | `projects` (root, optional sections) | Project can contain many asset types; sections optional. PHASE 1.8A adds owner/status/visibility lifecycle; PHASE 1.8B adds real model file upload/storage/delivery, while target asset_files/versions/scan state remains future. |
| `projects` (owner/draft/publish, no assets) | `projects` + `project_assets` | PHASE 1.5.2 adds owner-scoped upload/metadata/delete, public delivery with status/visibility re-checks and safe download/preview URLs. |
| `model_files` (files per model; now MIME/purpose/current metadata plus 1.8B storage_key/checksum) | `project_assets` + `asset_files` | Limited `project_assets` implemented (metadata, SHA-256, one local file, owner/public visibility rules); `model_files` implements 1.8B uploads/delivery but no scan status/versions; target `asset_files` with purpose/scan status and versions remains future. |
| `collections` (model-only join) | `collections` of projects (extend; owner/visibility) | Repurpose/extend; not the same as a project. |
| `licenses` (basic flags) | Richer license model (compatibility, marketplace/remix rules) | Additive license metadata; preserve seed rows. |
| `categories` (hierarchical seed) | Category/tag taxonomy | Keep/extend; add tags and richer facets. |
| No versions | `project_versions` + manifests | Immutable release snapshots. |
| No components/BOM | `components` + `project_components` + structured BOM | Catalog vs project selection vs physical build. |
| No guides | `build_guides` + `build_steps` | Structured, versioned learning content. |
| No discussions | `discussions` | Comments/Q&A/feedback with moderation. |
| No production specs | `production_specifications` (optional, separate) | Manufacturing extension, not core. |
| No user accounts (catalog only) | `users` + `sessions`/`auth_tokens` (PHASE 1.4) and creator/project ownership (PHASE 1.5.1) | E-mail/password authentication, hashed opaque tokens, CSRF, rate limits; minimal owner-scoped creator/project writes; no roles, collaborators or full authorization. |
| Read-only API | Authorized write/publish/upload APIs | PHASE 1.5.1 added owner-scoped writes; PHASE 1.5.2 adds authenticated/CSRF-protected uploads, metadata updates/deletes and public asset delivery with ownership/visibility checks. Idempotency, malware scanning and signed URLs remain future work. |
| English-only UI (before PHASE 1.3) | English default + Czech, i18n architecture | Locale routing/catalogs; content vs UI language. |
| 4 seed models | Backfilled seed + real creator content | Data migration/import in a later phase; not now. |

### 3.13 Evolution path (proposed, not now)

1. **PHASE 1.4–1.5.2 (implemented):** authentication, creator/project ownership, and metadata-only project asset upload/delivery. Later steps build on those contracts without rewriting them.
2. **Introduce the project model additively** when a real publishing/asset use case appears: new tables/entities alongside the current ones, with the current API still working. Backfill the 4 seed models as minimal projects (one 3D asset each) if the platform needs to migrate demo data.
3. **Dual-read/dual-write or feature flags** during the transition where needed; expose new endpoints alongside old ones; deprecate old fields rather than breaking clients immediately.
4. **Real user data:** if/when user accounts/uploads exist, a migration plan must include backup, validation, export/import, rollback/roll-forward, downtime or dual-write, and a clear owner. The current data is only seed/demo data, so the first mapping is simple; do not assume later user data is equally simple.
5. **Retire/reshape old entities** only after contracts are stable and telemetry shows no dependence. `models`/`model_files` can remain read-compatible for a transition period.

The exact migration strategy is an open design decision (see section 7), not a recommendation to do a big-bang rewrite now.

### 3.14 Non-goals / premature complexity

- No microservices, service mesh, event sourcing or distributed transaction framework for a four-model catalog.
- No separate service per asset type, no blockchain, no generic AI platform.
- No full CAD/EDA suite now; PCB Studio is a later, much larger product.
- No payments, marketplace or manufacturing integrations now.
- No content ownership/authorization, full Creator Studio/3D editor/AI. Authentication is implemented (PHASE 1.4), minimal owner-scoped creator/project writes exist (PHASE 1.5.1), and metadata-only project asset upload/delivery is implemented (PHASE 1.5.2); project versions, components/BOM, guides, discussions, production specs, full authorization, collaborators/teams and marketplace/manufacturing remain future work.
- No project/schema changes beyond PHASE 1.4 authentication, PHASE 1.5.1 `0004_creators_projects`, PHASE 1.5.2 `0005_project_assets` and PHASE 1.6 `0006_project_catalog`; full authorization, collaborators/teams and additional project children remain future work.
- No “build it for every future country/language/currency” speculative infrastructure; build the i18n seams that are cheap and defer the rest.

### 3.15 Open questions

- Exact version-manifest/asset-versioning model (join table vs nullable links vs asset versions) and how draft/published states interact.
- Whether accounts and creators are separate from day one, and how organizations/collaboration roles work.
- Which 3D formats and EDA/firmware integrations to support first, and how to validate them safely.
- Content translation workflow, terminology and whether project metadata can be multi-language.
- Licensing/remix/marketplace rules, especially commercial use, resale and share-alike.
- AI scope, provider/model strategy, cost controls and evaluation; how to label generated content.
- Manufacturing partner/liability/quality model and how production specs are validated.
- Analytics/privacy boundaries and creator analytics requirements.
- Whether collections are personal, creator-curated or both; how remix chains are displayed.
- Migration strategy for any real user data, if the project reaches that point before a clean break.