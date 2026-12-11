# PHASE 1.8A — Model Ownership & Lifecycle API

**Status:** implemented, committed, pushed and verified on GitHub.

**Implementation commit:** `69cabbbba10726983ca33efec575c2728a37366d` (`69cabbb`)  
**Report commit:** `87c3ad785eddc897fd4b256907ea8753331d6f9b` (`87c3ad7`)  
**Branch:** `main`  
**CI runs:** `48796314814` (implementation commit) — https://github.com/Hacktor1/FORMNEXA/actions/runs/48796314814, and `48796622522` (report commit) — https://github.com/Hacktor1/FORMNEXA/actions/runs/48796622522  
**CI result:** both runs success; Backend, PostgreSQL 17, Frontend and Docker jobs all green.  
**Verification date:** 2026-12-10/11 (Europe/Prague).

## Scope

PHASE 1.8A turns the metadata-only catalog into an owner-aware model lifecycle without adding uploads, binary storage or fake files. The phase adds a reversible Alembic migration, owner-only CRUD/lifecycle endpoints, SQL-scoped authorization, public/private/unlisted visibility rules, and regression tests for anonymous access, Creator gating, CSRF, cross-owner isolation, legacy seeds and all status/visibility combinations.

Explicit non-goals for this phase: model file uploads, real 3D file serving, thumbnails, scanning, signed URLs, S3 storage, model versioning, Creator Studio UI, roles/collaborators and full publishing workflows. Publishing fails closed until a valid current primary 3D file exists.

## Data model and migration

Alembic head is now `0007_model_ownership_lifecycle` (`apps/api/app/db/alembic/versions/0007_model_ownership_lifecycle.py`).

### `models`

- `owner_user_id`: nullable integer, FK `users.id` with `ON DELETE CASCADE`, indexed. Legacy seed models keep `NULL` ownership and remain public/published curated rows.
- `status`: `String(20)`, not null, default `draft`, check `IN ('draft','published')`, indexed. Legacy rows are backfilled to `published`.
- `visibility`: `String(20)`, not null, default `private`, check `IN ('private','public','unlisted')`, indexed. Legacy rows are backfilled to `public`.
- New rows therefore start `draft/private`; legacy seed rows stay `published/public` with `NULL` owner.
- Indexes include owner/status/visibility and `updated_at`; the migration also seeds the `models` sequence row to `4` for SQLite bigint allocation.

### `model_files`

- Adds nullable `mime_type`, non-null `purpose` with check `IN ('preview','primary','source','thumbnail')`, non-null `is_current`, and nullable `superseded_at`.
- Adds a consistency check that a current file has `superseded_at IS NULL`; legacy file rows, if any, are made current during the backfill.
- `model_files` remains empty in the seed. No upload endpoint or speculative versioning/scan state is added.

The migration is additive and reversible. `downgrade` drops the new columns/indexes/constraints and restores the prior schema; `upgrade` re-applies it. SQLite uses a batch table rebuild where a column participates in a foreign key; PostgreSQL drops columns directly. Both paths are exercised by `tests/test_migrations.py`.

## API

Base path `/api`. All owner endpoints require a verified session; mutations additionally require `X-CSRF-Token`. The owner id is never accepted from the request body or query.

| Method | Path | Behavior |
| --- | --- | --- |
| POST | `/api/models/me` | Create a model as `draft/private`. Requires a Creator profile. `status`/`visibility` in the body are rejected. Duplicate slug → 409; validation → 422. |
| GET | `/api/models/me` | Owner list including drafts/private/unlisted. Query: `q`, `status`, `visibility`, `category`, `limit` (1–100), `offset` (>= 0). |
| GET | `/api/models/me/{slug}` | Owner detail; 404 for foreign/missing. |
| PATCH | `/api/models/me/{slug}` | Owner update of editable metadata/category/license; 404 foreign/missing; 409 on conflicts. |
| DELETE | `/api/models/me/{slug}` | Owner delete; 204; 404 foreign/missing. |
| POST | `/api/models/me/{slug}/publish` | Owner publish. Requires title/description and a current primary GLB/GLTF file with storage path and non-zero size; otherwise 409. Default visibility `public`; optional `visibility` may be `public` or `unlisted`. |
| POST | `/api/models/me/{slug}/unpublish` | Owner unpublish; sets `draft/private`; 409 if already draft. |
| GET | `/api/models` | Public listing/search: only `status='published' AND visibility='public'`. |
| GET | `/api/models/{slug}` | Public detail: only published + public/unlisted; drafts/private/foreign return 404. |

Public DTOs expose an explicit allowlist: id/slug/title/description/category/author/license metadata, file metadata and the prepared 3D preview slot. They omit owner ids, storage paths, checksums, sessions and CSRF tokens. Owner DTOs may include lifecycle/ownership fields because the route is already ownership-scoped.

## Authorization and lifecycle rules

- **Ownership is server-side:** create binds `owner_user_id = session.user.id`; read/update/delete/publish use `Model.owner_user_id == user_id` in the SQL predicate. Foreign and nonexistent slugs are indistinguishable and return 404.
- **Draft/private:** owner only. They are excluded from public listing and public detail.
- **Published/public:** public listing and public detail.
- **Published/unlisted:** public detail only; excluded from public listing, matching the existing project policy. Direct URL access is a deliberate policy, not protection against a leaked link.
- **Unpublish:** sets both `status='draft'` and `visibility='private'`; the model is no longer publicly reachable.
- **Publish:** fail-closed. It refuses incomplete models (missing title/description or no valid current primary 3D file) with 409. There is no upload endpoint and no fake file created to satisfy publish.
- **CSRF/session:** all owner mutations require a verified session and CSRF token; reads require a session but not CSRF. The Creator gate is enforced on create.

## Tests and verification

### Backend — SQLite

**185 passed, 1 skipped** (186 collected). The skipped test is the PostgreSQL marker. `tests/test_model_ownership.py` contains 17 tests covering:

- anonymous create/read/update/delete/publish and non-Creator rejection;
- Creator draft creation, list/read/update, owner filters;
- cross-owner read/update/delete/publish 404;
- forged owner IDs/status/visibility in create/update bodies → 422;
- CSRF missing/invalid → 403;
- draft/private leakage through public listing/detail;
- published/public visibility and published/unlisted direct access;
- unlisted hidden from listing but reachable by direct URL;
- unpublish to draft/private; incomplete publish 409; legacy seed immutability/public access;
- public DTO isolation (no owner id/storage path/checksum);
- owner-list `q` and category filtering.

`tests/test_migrations.py` adds SQLite/PG downgrade/re-upgrade, defaults/backfill, constraints, sequence row and index checks. `tests/test_project_assets.py` keeps the legacy asset suite green.

### Backend — PostgreSQL 17

Full suite with `TEST_DATABASE_URL` set: **186 passed** (the PostgreSQL marker is included), plus the migration marker **1 passed**. The independent CI PostgreSQL job runs the full suite and migration tests separately.

### Frontend

**88 passed in 20 files** (Vitest). `npm run lint`, `npm run typecheck` and `npm run build` are clean; the production homepage/EN/CS checks pass.

### Docker

Built with Podman (`formnexa-api:18a`) from `infrastructure/docker/Dockerfile.api` and ran against a local PostgreSQL 17 container with `RUN_MIGRATIONS=true`:

- `/healthz` returned `{"status":"ok","service":"FORMNEXA","environment":"production","database":"reachable"}`;
- `/api/models` returned 4 public models (`starter-robot-arm`, `desktop-calculator`, `smart-lock`, `modular-rack`);
- anonymous `/api/models/me` returned 401;
- OpenAPI exposes all owner routes and the public routes.

The image builds and runs as the non-root `appuser`; the entrypoint applies migration head before starting uvicorn.

### CI

GitHub Actions run **`48796314814`** for commit `69cabbbba10726983ca33efec575c2728a37366d` is green for all four jobs:

- Backend (Python) — SQLite suite;
- PostgreSQL 17 — full suite plus migration tests;
- Frontend (Next.js) — tests, lint, typecheck, production build and homepage checks;
- Docker (API image) — build, PostgreSQL 17 migration, health and data checks.

The CI log also shows a non-fatal GitHub-hosted Node.js 20 deprecation annotation from `actions/checkout@v4`/`actions/setup-node@v4`; all job conclusions are `success`.

## Files

- New API: `apps/api/app/db/alembic/versions/0007_model_ownership_lifecycle.py`, `apps/api/app/schemas/models.py`, `apps/api/app/services/model_lifecycle.py`.
- Modified API: `apps/api/app/api/models.py`, `apps/api/app/db/models.py`, `apps/api/tests/test_migrations.py`, `apps/api/tests/test_project_assets.py`.
- New tests: `apps/api/tests/test_model_ownership.py`.
- Docs: `README.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/ROADMAP.md`, `docs/SECURITY.md`, this report, and `REPORT.md`.

## Known limitations / not implemented

- No model/file uploads, binary storage, real 3D serving, thumbnails, conversion, malware scanning or signed URLs/S3.
- `model_files` remains metadata-only and empty in the seed; publishing cannot succeed until a real primary file exists.
- Legacy seed models remain curated `published/public` rows with `NULL` ownership and are not editable by ordinary users.
- Unlisted direct URL is a visibility policy, not a defense against a leaked link.
- No roles, collaborators, organizations, team permissions, model versioning, Creator Studio UI or full publishing workflow.
- No production deployment, load testing, backup/restore drill or monitoring; local Docker verification used Podman because the local Docker daemon is not usable.
- Minimal browser E2E was not run; verification is API/test-level plus production SSR/HTML checks.

## Next

PHASE 1.8B can start only after this phase is accepted. The natural next step is a real model upload/storage pipeline with content validation, file serving/signed URLs, thumbnail/preview generation and scan metadata, then a Creator Studio model list/editor.

---

## Post-implementation review fix — ea77b54

An independent review after the 1.8A implementation found a real runtime defect: `model_summary()` constructed `LicenseSummary` without importing it from `app.schemas.content`. Any owner model with a license therefore failed with `NameError` on `POST /api/models/me`, `GET /api/models/me` and `GET /api/models/me/{slug}`. The review also found a related defect in `update_model()`: it updated `license_id`/`category_id` but did not assign the corresponding SQLAlchemy relationship attributes. Because the session uses `expire_on_commit=False`, a PATCH returned the pre-update license/category instead of the new values.

Fix commit `ea77b544a6e0bb73ce5377c1cc7f545a24a2dfef` (`ea77b54`):

- imports `LicenseSummary` from `app.schemas.content`;
- assigns `model.license = license` and `model.category = category` after resolving the catalog rows, so PATCH responses and subsequent reads use the new relationships;
- adds regression tests for create/list/detail with a license, PATCH license followed by list/detail, and PATCH category followed by list/detail;
- adds coverage for owner-list `status`/`visibility` filters and unknown category (empty result), unpublish on a draft (409), and publish on an already-published model (409).

Regression proof: with the import temporarily removed, `test_license_is_returned_on_create_list_and_read` failed with `NameError: name 'LicenseSummary' is not defined` at `model_summary()`; after restoring the fix it passes.

Verification for the fix:

- SQLite: **190 passed, 1 skipped** (191 collected); the skipped test is the PostgreSQL marker.
- PostgreSQL 17: **190 passed** with `-m "not postgres"` plus **1 passed** migration marker (`-m postgres`), i.e. **191 total**.
- `model_lifecycle.py` coverage: **94%** (132 statements, 8 missed). Lines 101 and 114-115 are the no-file public file/preview branches; lines 292-296 are publish success, which intentionally cannot be exercised without a real primary file because 1.8A has no upload endpoint and forbids creating fake files.
- Frontend: **88 passed in 20 files**; `npm run lint`, `npm run typecheck` and `npm run build` clean; production EN/CS homepage checks pass.
- Docker API image rebuilt with Podman from `infrastructure/docker/Dockerfile.api`, started against PostgreSQL 17 with migrations: `/healthz` 200, `/api/models` 200 with the same four public models.
- API contract, ownership rules and security posture are unchanged. No public endpoint returns draft/private; owner ids and storage paths remain hidden from public DTOs.

CI run **`48809797506`** — https://github.com/Hacktor1/FORMNEXA/actions/runs/48809797506 — targets `ea77b544a6e0bb73ce5377c1cc7f545a24a2dfef` and is green for all four jobs: Backend (Python), PostgreSQL 17, Frontend (Next.js) and Docker (API image).

Known limitations from 1.8A remain: no uploads/file serving/thumbnails/scanning/signed URLs; legacy NULL-owned seeds are curated and non-editable; unlisted direct URL is policy, not leak protection; no roles/collaborators/versioning/Creator Studio; no production deployment/load/backup drill or browser E2E.