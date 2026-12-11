# FORMNEXA

FORMNEXA is a model discovery platform for 3D printable products: search a
catalogue of models by slug, title or description (plus a category filter),
with a clear API and a small, dependency-light web front end. It is not a simple STL
catalogue — it is designed to become a global DIY ecosystem: projects that can
connect 3D models, PCB/electronics, firmware, components, documentation, build
guides and (much later) manufacturing. The long-term vision and roadmap are in
[`docs/VISION.md`](docs/VISION.md) and [`docs/ROADMAP.md`](docs/ROADMAP.md).

**Status:** PHASE 0 foundation, the PHASE 1.2.1 audit hardening, the PHASE 1.3 localization pass, the PHASE 1.3.1 brand/ecosystem pass, the **PHASE 1.4 authentication foundation**, **PHASE 1.5.1 creator identity and project ownership**, **PHASE 1.5.2 secure project asset upload and delivery** and **PHASE 1.6 Project Experience & Creator Workspace** are implemented and verified locally. The API, migrations, Docker image and web UI are verified locally. PHASE 1 (design system, homepage, Explore, model cards, detail page, pagination) and PHASE 1.3 (English/Czech locale routing, catalogs, localized metadata and the Next.js 16 proxy) are implemented. PHASE 1.5.2 adds metadata-only project assets, content-validated uploads (STL/3MF/GLB/JPEG/PNG/WebP), SHA-256, quotas, a workspace manager and visibility-gated delivery. PHASE 1.6 adds workspace Draft/Published and status/visibility filtering, project detail 2.0 with creator identity, asset gallery/downloads and owner-only actions, public creator portfolios with published-only project lists/counts/empty states, and Explore model/project views with real project search, content-type filters and URL-preserving pagination. Full Creator Studio, malware scanning, signed URLs/S3 storage, PCB/firmware integration, AI, marketplace and manufacturing remain not implemented; PHASE 1.4 authentication is e-mail/password only, PHASE 1.5.1 adds one creator profile per account plus owner-scoped project drafts, publishing and public discovery, and PHASE 1.5.2 adds the asset layer. PHASE 1.8A adds owner-scoped model draft/lifecycle APIs, SQL-scoped ownership, public/private/unlisted visibility and a reversible `0007` migration; it does not add uploads or file serving. Roles, collaborators and team permissions remain absent. PHASE 1.8D connects the Creator workflow to the public library: public model details render a real GLB/GLTF viewer when a valid preview exists, fall back to the media/thumbnail treatment for STL/3MF, expose safe download/preview links, link authors with creator slugs, and add `author_slug` to public list/detail responses. Browser E2E covers the public explore/detail/Czech workflow and an optional configured GLB model.

## What is implemented

- **API (FastAPI):** `GET /healthz` reports service/database health.
  `GET /api/models` accepts `q` (case-insensitive search across `slug`,
  `title` and `description`), `category` (category slug) and
  `limit` (1–500, default 100) / `offset` (>= 0), and returns
  `count`, `total`, `limit`, `offset`, `query`, `category` and `models`
  for public rows only. `GET /api/models/{slug}` returns one public model with
  metadata, file metadata and a prepared 3D preview slot. The seed contains
  4 models: `starter-robot-arm`, `desktop-calculator`, `smart-lock`,
  `modular-rack`.
- **Web (Next.js App Router + React):** `/` is a server component with a native GET form (`action="/explore" method="get"`, no JavaScript required for search). `/explore` is dynamic, accepts the same filters, renders results, a 12-per-page grid, pagination (preserving `q`/`category`), an empty state, an out-of-range page state and an API-error state. `/models/[slug]` renders a detail page with metadata, file metadata, a prepared 3D slot, loading/error/404 states; a missing/non-public slug returns HTTP 404 via the proxy. The UI shows real data only; there are no fake model counts.
- **Localization (PHASE 1.3):** English is the default (`/`) and Czech is `/cs`; both use the same routes with a locale prefix. A shared message catalog supplies UI strings, the `<html>` language comes from the active locale, dates/numbers/file sizes use `Intl`, and Czech pluralization follows 1 / 2–4 / 5+ rules. A language switcher preserves the current page and query string. Per-page metadata emits localized titles/descriptions, canonical URLs and hreflang alternates for both locales. Canonical/hreflang URLs use `NEXT_PUBLIC_SITE_URL` or `VERCEL_URL` when set; otherwise they fall back to `http://localhost:3000`. Model content is never translated; only interface copy is localized.
- **Data:** SQLAlchemy + Alembic. PostgreSQL 17 in Docker; SQLite locally.
  Migration `0001_init` creates the seven catalog entities (`authors`, `categories`,
  `licenses`, `models`, `model_files`, `collections`, `collection_models`),
  seeds 5 authors, 6 categories, 5 licenses and 4 models, and creates a
  unique `ix_categories_slug` index. `0002_auth` adds the four authentication
  tables (`users`, `sessions`, `auth_tokens`, `auth_audit_events`) and
  `0003_sessions` exposes the public `sessions` table. `0004_creators_projects`
  extends `authors` with nullable `slug`, `website` and unique nullable
  `user_id` (one profile per account), adds the `projects` table (owner,
  creator, status/visibility checks, optional upstream fork parent) and an
  explicit `id_sequences` table for SQLite bigint PKs; `0005_project_assets`
  adds the metadata-only `project_assets` table with owner/project/status
  checks, order, MIME/size/SHA-256/original name and a local storage key;
  `0006_project_catalog` adds nullable `category_id`/`license_id` references
  to projects, indexes on them and an `updated_at` index for workspace recency
  and sorted discovery; `0007_model_ownership_lifecycle` adds nullable
  `models.owner_user_id` (FK users, ON DELETE CASCADE), constrained
  `status`/`visibility` with lifecycle indexes, and
  `model_files.mime_type`/`purpose`/`is_current`/`superseded_at` with a
  purpose check and current/superseded consistency check. It backfills legacy
  models as published/public with NULL ownership and defaults new rows to
  draft/private; `alembic upgrade head` is `0007_model_ownership_lifecycle`.
- **Docker:** single-stage API image (no build stage), non-root `appuser`,
  `ENTRYPOINT` that runs `alembic upgrade head` when `RUN_MIGRATIONS=true`,
  uvicorn with 4 workers, a `/healthz` healthcheck, and a compose file with
  PostgreSQL 17 plus `depends_on: service_healthy`.
- **Security:** production rejects a missing/short/placeholder `SECRET_KEY`
  (including every `.env.example` placeholder), a common or placeholder
  database password and a CORS wildcard; CORS uses an explicit
  allow-list from `CORS_ORIGINS`; `.env` is ignored and `.env.example`
  contains placeholders only.
- **Authentication (PHASE 1.4/1.4.3):** e-mail/password registration, login/logout, independent opaque cookie sessions with idle/absolute expiry, CSRF on cookie mutations, single-use hashed e-mail verification and password-reset tokens, Argon2id password hashing, generic error responses, login rejection of unverified accounts, password change that revokes every session and issues a fresh current session, production `__Host-`/`Secure` cookies, rate limiting and audit events. Project content remains read-only outside assets; authentication alone grants no content ownership or authorization, while PHASE 1.5.1 adds owner-scoped creator/project writes, PHASE 1.5.2 adds owner-scoped asset uploads and PHASE 1.8A adds owner-scoped model lifecycle writes.
- **Creator identity (PHASE 1.5.1):** one authenticated account owns at most one `Author` profile (no duplicate creator table); the profile adds a unique slug, biography, profile-image URL and optional website. `POST /api/creators`, `PATCH /api/creators/me` and public `GET /api/creators/{slug}` implement create/update/read; public DTOs exclude email, user ids, sessions and CSRF. Legacy authors with no slug/account remain visible and referenced by existing models.
- **Project ownership (PHASE 1.5.1):** `projects` adds owner, creator, status, visibility, optional upstream/fork parent and timestamps; new projects are private drafts. `POST /api/projects`, `GET /api/projects`, `GET/PATCH/DELETE /api/projects/me/{slug}`, `POST /api/projects/me/{slug}/publish` and `/unpublish` are owner-scoped; `GET /api/projects/{slug}` and `GET /api/projects` are public. The public predicate is published + public or unlisted; private/draft rows return 404, and unlisted rows are hidden from listing but reachable by direct URL. Ownership is enforced in the SQL query, never from a client-supplied account id, and foreign/non-existent resources return 404.
- **Model ownership and lifecycle (PHASE 1.8A):** migration `0007_model_ownership_lifecycle` adds nullable `models.owner_user_id` (FK users, ON DELETE CASCADE), constrained `status`/`visibility`, lifecycle indexes, and `model_files.mime_type`/`purpose`/`is_current`/`superseded_at` with a purpose check and current/superseded consistency check; it backfills legacy models as published/public with NULL ownership and defaults new rows to draft/private. Owner `POST/GET /api/models/me` (with `q`, `status`, `visibility`, `category`, `limit` and `offset`), `GET/PATCH/DELETE /api/models/me/{slug}`, `POST /api/models/me/{slug}/publish` and `/unpublish` are session- and CSRF-scoped; ownership is part of the SQL predicate, so foreign/nonexistent models return 404 and new models start draft/private. Public listing/search filters `status='published' AND visibility='public'`; public detail accepts published public/unlisted, while drafts/private and foreign models return 404. Publishing requires title/description and a current primary 3D file and returns 409 otherwise, so there is no fake upload path. Public DTOs omit owner ids, storage paths and checksums; 17 tests cover anonymous/non-Creator/forged-owner/CSRF/cross-owner/draft leakage/visibility/unpublish/incomplete publish/legacy immutability/DTO isolation and owner-list filters, plus SQLite/PostgreSQL downgrade/re-upgrade.
- **Project assets (PHASE 1.5.2):** migration `0005_project_assets` adds `project_assets` with owner/user/project/status checks, order, MIME, size, SHA-256, original name and timestamps; bytes live in a local `AssetStorage` root outside the web root, not in PostgreSQL. `POST/PATCH/DELETE /api/projects/me/{slug}/assets` is owner+CSRF-scoped, `GET /api/projects/me/{slug}/assets` lists owned assets, and public `GET /api/projects/{slug}/assets` plus download/preview re-check the project's current status/visibility. Validation is content-based (magic bytes, allowlist, 50 MB file / 1 GB account quotas), 3MF is checked as a ZIP without extraction, and delete removes the metadata and storage best-effort. Public DTOs never expose storage keys or paths. Frontend adds the workspace asset manager, public gallery, EN/CS keys and 16 backend/1 frontend asset regression tests.
- **Workspace and project detail (PHASE 1.6):** `/workspace/projects` and `/cs/workspace/projects` reuse `WorkspaceProjectsPage` with Draft/Published and status/visibility filters, pagination that preserves filters, first-run/filtered/empty/error states and owner-only edit/publish/delete/asset actions and catalog category/license assignments. `/projects/[slug]` presents creator identity, description, metadata, status/visibility badges, sticky sections, owner `ProjectActions`, `ProjectAssetGrid` and a downloadable file table; GLB/image previews are real, unsupported formats show no preview placeholder, and public/draft/private visibility is enforced by the API.
- **Creator profiles and Explore (PHASE 1.6):** `/creator/[slug]` shows the public profile, published-only project count and a 12-per-page project grid with an owner edit-profile action; public creators never expose email, user ids or private/draft projects. `/explore` is unified discovery with a `view=models|projects` URL state, model and project feeds, real project search, category/content-type filters and pagination that preserves `q`, category, `content_type`, `view` and page; `/projects` adds content-type pills and resets pagination when the filter changes. All new UI copy is EN/CS and the workspace/Explore components are shared by locale.
- **Tests/CI:** backend **185 passed, 1 skipped** (186 collected) on SQLite, including 17 model ownership tests, 16 asset tests, 48 authentication/session tests, 27 creator/project tests, 3 startup-configuration tests and 5 dependency-pin regressions; the PostgreSQL migration/full-suite job passes on PostgreSQL 17 in CI; frontend **88 passed** in 20 files; lint/typecheck/build 0. GitHub Actions runs backend, PostgreSQL, frontend and Docker jobs; the latest run for this change set is recorded in `REPORT.md`. CI uses dummy values only.

## Quick start

### Backend

```bash
cd apps/api
uv sync --extra dev
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

The API is then on `http://127.0.0.1:8000`. Health:
`http://127.0.0.1:8000/healthz`.

### Frontend

```bash
cd apps/web
npm ci
npm run dev
```

Open `http://localhost:3000`. The API address is read from the non-public
`API_BASE_URL` variable by `/explore` at request time. Set it in the
environment where Next.js runs, e.g.
`API_BASE_URL=http://127.0.0.1:8000 npm run dev`; no rebuild is needed to
change it. For `next start`, set the same variable in the runtime
environment. Do not use `NEXT_PUBLIC_API_URL` for this — it would embed the
address in the client JavaScript.

### Docker Compose

```bash
cp .env.example .env   # set SECRET_KEY and POSTGRES_PASSWORD
docker compose -f infrastructure/docker/docker-compose.yml up --build
```

Open `http://127.0.0.1:8000/healthz`. Compose requires both variables
(`POSTGRES_PASSWORD` and `SECRET_KEY`) and publishes the API on
`127.0.0.1:8000`. A Docker daemon is required for this path; on this host
Docker is not usable, and the image was verified with Podman instead.

## Tests

```bash
cd apps/api && uv run pytest -q
```

Result in this workspace: **185 passed, 1 skipped** (186 collected). The skipped test is the PostgreSQL migration test; run it with a reachable PostgreSQL URL:

```bash
cd apps/api
TEST_DATABASE_URL='postgresql+psycopg://user:***@localhost:5432/formnexa' uv run pytest -q -m postgres
```

Frontend:

```bash
cd apps/web
npm ci
npm test
npm run lint
npm run typecheck
npm run build
```

Current result: **88 tests passed in 20 files**, lint 0, typecheck 0, build 0.

## API

| Method | Path | Description |
| --- | --- | --- |
| GET | `/healthz` | Liveness/health plus database reachability and request id. |
| GET | `/api/models` | List/search public models; `q` searches `slug`, `title` and `description`. Query: `q`, `category`, `limit` (1–500), `offset`. Response: `count`, `total`, `limit`, `offset`, `query`, `category`, `models`. |
| GET | `/api/models` | List/search public models; `q` searches `slug`, `title` and `description`. Query: `q`, `category`, `limit` (1–500), `offset`. Response: `count`, `total`, `limit`, `offset`, `query`, `category`, `models`. Only published/public rows are listed. |
| GET | `/api/models/{slug}` | Public model detail: metadata, file metadata and `preview3d` (`supported_formats`, `format`, `url`). 404 for private/draft/foreign; published unlisted rows are reachable directly. |
| GET | `/api/models/me` | Owner's model list with `q`, `status`, `visibility`, `category`, `limit` and `offset`; includes drafts/private/unlisted owned by the session. |
| POST | `/api/models/me` | Create a model as a draft/private. Requires session + CSRF. `status`/`visibility` are rejected in the body; a valid creator profile is required. |
| GET/PATCH/DELETE | `/api/models/me/{slug}` | Owner-only model detail/update/delete. Foreign or missing slugs return 404. |
| POST | `/api/models/me/{slug}/publish` | Owner-only transition draft → published. Requires session + CSRF and a current primary 3D file; incomplete models return 409. |
| POST | `/api/models/me/{slug}/unpublish` | Owner-only transition published → draft/private. Requires session + CSRF. |
| POST | `/api/creators` | Create the authenticated user's creator profile (one per account). Requires session + CSRF. 409 if a profile already exists. |
| PATCH | `/api/creators/me` | Update the authenticated user's creator profile. Requires session + CSRF. |
| GET | `/api/creators/{slug}` | Public creator profile: display name, slug, biography, profile image, website and timestamps. No account data. |
| GET | `/api/creators/{slug}/projects` | Public creator portfolio: published public/unlisted projects only, with the same q/category/content_type/sort/pagination filters. |
| POST | `/api/projects` | Create a project as a private draft. Requires session + CSRF; `visibility` is rejected in the body. |
| GET | `/api/projects` | Authenticated owner's project list. |
| GET/PATCH/DELETE | `/api/projects/me/{slug}` | Owner-only project detail/update/delete. Foreign or missing slugs return 404. |
| POST | `/api/projects/me/{slug}/publish` | Owner-only transition draft → published. Requires session + CSRF. |
| POST | `/api/projects/me/{slug}/unpublish` | Owner-only transition published → draft. Requires session + CSRF. |
| GET | `/api/projects/{slug}` | Public project detail; 404 for private/draft and for unpublished projects. |
| GET | `/api/projects?creator=&q=&category=&content_type=&sort=&limit=&offset=` | Public discovery: published + public or unlisted only, with content-type, category and sort filters. Unlisted rows are excluded from listing but remain direct-URL reachable. |

Example:

```bash
curl -fsS 'http://127.0.0.1:8000/api/models?q=rack' | jq
```

## Layout

```text
.
├── apps/
│   ├── api/
│   │   ├── app/
│   │   │   ├── api/            # health, models
│   │   │   ├── core/           # settings, middleware
│   │   │   └── db/             # SQLAlchemy models, Alembic
│   │   ├── tests/              # 6 test files + conftest
│   │   ├── alembic.ini
│   │   └── pyproject.toml
│   └── web/
│       ├── app/page.tsx        # server component + search form
│       ├── app/explore/page.tsx# filtered, dynamic results
│       ├── app/models/[slug]/  # localized detail page + 404
│       ├── proxy.ts            # locale header + model 404 guard
│       ├── lib/i18n/           # catalogs, routing, formatting, metadata
│       ├── components/layout/  # header, footer, language switcher
│       └── package.json
├── infrastructure/docker/      # Dockerfile, entrypoint, compose
├── docs/
│   ├── AUDIT_FIX_REPORT.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── PHASE_1.8A_REPORT.md
│   ├── ROADMAP.md
│   ├── SECURITY.md
│   └── VISION.md
├── .github/workflows/ci.yml
├── requirements.lock.txt
└── uv.lock
```

## Documentation

- [`REPORT.md`](REPORT.md) — current verification report and next steps.
- [`docs/VISION.md`](docs/VISION.md) — expanded product vision: global DIY ecosystem, project-centric concept, current vs long-term.
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — staged roadmap: foundation/model library → creator studio/community → PCB/firmware/ecosystem → studio/AI → marketplace → manufacturing.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — current runtime/data/API facts and proposed project/asset architecture.
- [`docs/DATABASE.md`](docs/DATABASE.md) — current schema/seed/migration and proposed target entities.
- [`docs/PHASE_1.8A_REPORT.md`](docs/PHASE_1.8A_REPORT.md) — model ownership/lifecycle implementation, migration, API, tests, security and CI verification.
- [`docs/AUDIT_FIX_REPORT.md`](docs/AUDIT_FIX_REPORT.md) — technical audit, fixes, changed files, test results and residual limitations.
- [`docs/SECURITY.md`](docs/SECURITY.md) — security baseline and configuration.
- [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) — visual and interaction design system.

## Note on scope

This repository is a verified PHASE 0/PHASE 1.2.1/PHASE 1.3 foundation, extended by the PHASE 1.4/1.4.3 authentication work, PHASE 1.5.1 creator identity and project ownership, PHASE 1.5.2 secure project asset upload and delivery, and PHASE 1.6 project experience/creator workspace/Explore work: metadata-only `ProjectAsset` rows with content-validated STL/3MF/GLB/JPEG/PNG/WebP uploads, SHA-256, quotas, owner/CSRF-scoped APIs and visibility-gated delivery; workspace Draft/Published and status/visibility filters; project detail with asset gallery and owner actions; public creator portfolios restricted to published public/unlisted projects; and Explore model/project views with real project search, content-type filters and URL-preserving pagination; PHASE 1.8A adds owner-scoped model draft/lifecycle APIs, SQL-scoped ownership, public/private/unlisted visibility and a reversible `0007` migration. PHASE 1.8D adds public GLB/GLTF model-detail presentation with a safe fallback for STL/3MF, file download/preview actions, author profile links, additive `author_slug` on public model responses, and optional Playwright coverage for the public explore/detail/Czech workflow. The broader global DIY ecosystem — full Creator Studio, PCB/firmware integration, AI, marketplace and manufacturing — is documented in `docs/VISION.md` and `docs/ROADMAP.md` as future work. Uploads are metadata-only and malware scanning, signed URLs/S3 storage and a browser 3D editor remain outside this phase.