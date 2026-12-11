# PHASE 1.8B — Model File Upload & Storage API

**Status:** implemented, committed, pushed and verified on GitHub. The phase is ready for independent review; PHASE 1.8C has not started.

**Implementation commit:** `ac8bf17c02835e1617574c71da6c3d14812625a1` (`ac8bf17`)  
**Branch:** `main`  
**CI run:** `48830634371` — https://github.com/Hacktor1/FORMNEXA/actions/runs/48830634371  
**CI result:** success for all four jobs — Backend (Python), PostgreSQL 17, Frontend (Next.js) and Docker (API image).  
**Verification date:** 2026-12-11 (Europe/Prague).

## Scope

PHASE 1.8B adds safe owner upload, storage, listing, deletion and owner/public delivery for real STL/3MF/GLB model files. It builds on PHASE 1.8A and reuses the PHASE 1.5.2 Project Asset infrastructure, but keeps `ProjectAsset` and `ModelFile` as separate entities and does not introduce a second storage system.

Explicit non-goals: a complete Creator upload UI, a new 3D viewer, thumbnails, 3D conversion, malware scanning, signed URLs/S3, model versioning beyond primary replacement, roles/collaborators and production deployment. Publishing remains fail-closed without a valid current primary file.

## Data model and migration

Alembic head is `0008_model_files_storage` (`apps/api/app/db/alembic/versions/0008_model_files_storage.py`).

### `model_files`

- Adds nullable `storage_key` (512 chars), unique `uq_model_files_storage_key`, and opaque random storage keys. Legacy `storage_path` remains only for pre-1.8B rows.
- Adds `uq_model_files_one_current_primary`: a partial unique index for `purpose='primary' AND is_current`, enforcing one current primary per model at the database level.
- Adds `quota_locks` (`user_id` PK, `updated_at`) for per-account quota serialization.
- Adds a `model_files` sequence row and backfills the newest legacy current primary per model before adding the partial unique index.
- Existing metadata (`filename`, `format`, `size`, `checksum`, `mime_type`, `purpose`, `is_current`, `superseded_at`) is retained; `checksum` is SHA-256 and `size` is the validated byte length.

The migration is additive and reversible on SQLite and PostgreSQL. `downgrade` drops the new indexes/table/sequence and restores the prior schema; `upgrade` re-applies it. `tests/test_migrations.py` covers fresh upgrade, downgrade/re-upgrade and PostgreSQL 17.

### Seed compatibility

The seed still has 4 public models and no model files. Legacy published/public models remain readable; models with no current primary cannot be published. Seed rows with NULL ownership remain curated/non-editable, as in PHASE 1.8A.

## API

Base path `/api`. Owner routes require a verified session with an active Creator profile; mutations additionally require `X-CSRF-Token`. The owner id is never accepted from the request.

| Method | Path | Behavior |
| --- | --- | --- |
| POST | `/api/models/me/{slug}/files?purpose=primary\|source\|preview` | Owner/Creator upload. Content is streamed and validated; returns 201 with the file list. Invalid bytes/fake MIME, wrong purpose, quota, oversize or non-owner → 400/403/404/409/413/422 as appropriate. |
| GET | `/api/models/me/{slug}/files` | Owner list including superseded files and current state; 404 for foreign/missing. |
| DELETE | `/api/models/me/{slug}/files/{file_id}` | Owner delete; 204. Deleting the current primary demotes the model to draft/private and removes the blob; deleting source/preview leaves model state unchanged. |
| GET | `/api/models/{slug}/files/{file_id}/download` | Public only for published public/unlisted models; owner for any owned model; otherwise 404. Correct MIME and safe `Content-Disposition`. |
| GET | `/api/models/{slug}/files/{file_id}/preview` | GLB only; owner or public for published public/unlisted; otherwise 404. |

Public DTOs expose an allowlist: filename, format, size, MIME, purpose/current flags, download/preview URLs and timestamps. They never expose storage keys, storage paths, checksums, internal ids beyond the public file id, owner ids or sessions.

## Security and lifecycle

- **Ownership and Creator gating:** owner is derived from the session; model/file routes use a SQL predicate on `Model.owner_user_id`. Foreign/missing models return 404, not 403.
- **Upload streaming:** the request is streamed to a random server-side key in bounded chunks. The per-file limit is enforced while reading, not only from `Content-Length`; memory use stays bounded. Content-Length is not trusted as the only limit.
- **Content validation:** client filename/Content-Type are not trusted. Magic-byte parsers derive STL/GLB/3MF and canonical MIME; malformed bytes and fake MIME return 400 with no storage row/blob. Filenames are sanitized and traversal rejected; the client filename never forms a path.
- **3MF safety:** inspected as an in-memory ZIP without extraction; rejects path traversal, enforces total-uncompressed (200 MiB) and model-XML (16 MiB) limits. No filesystem extraction.
- **SHA-256 and size:** computed from the validated stream and stored with the row.
- **Quotas and concurrency:** 50 MiB per file and 1 GB per account (shared with ProjectAsset bytes), checked before/after the write under a per-user lock and model row lock. Concurrent uploads and concurrent primary replacement are serialized; a failed commit rolls back the database and removes the new blob. A failed write leaves no metadata row.
- **One current primary:** partial unique index plus application-level superseded marking; replacement is atomic and the old row is marked superseded before the new row is inserted.
- **Lifecycle:** publishing requires a current supported primary (STL/3MF/GLB). Deleting the last current primary demotes the model to draft/private. Deleting source/preview does not alter model state.
- **Delivery:** permission is re-checked on every download/preview request. Public access is limited to published public/unlisted models; draft/private and foreign files return 404. Public DTOs are allowlisted; unauthorized access is 404, not 403.
- **No false claims:** malware/virus scanning is not implemented and is not advertised. Signed URLs/S3 and asynchronous scanning are explicit future work.

## Tests and verification

### Backend — SQLite

**214 passed, 1 skipped** (215 collected). The skipped test is the PostgreSQL marker. `tests/test_model_files.py` adds 24 tests covering:

- uploads for STL, 3MF and GLB; primary/source/preview purposes;
- invalid content and fake MIME, oversized content, traversal filename;
- sequential quota and concurrent quota/primary races;
- one-current-primary, primary replacement and old-row supersession;
- rollback/database failure and blob cleanup;
- deletion, last-primary demotion, source/preview deletion, non-primary deletion;
- private/public/unlisted access, draft revocation, cross-owner 404;
- publish without primary, invalid legacy primary, public DTO isolation;
- 3MF traversal and compressed/model-XML limits;
- commit-failure atomicity.

`tests/test_migrations.py` was extended for 0008 and PostgreSQL; `tests/test_project_assets.py` keeps the legacy asset suite green.

### Backend — PostgreSQL 17

Full suite with `TEST_DATABASE_URL` set: **215 passed**. The PostgreSQL marker is included. The independent CI PostgreSQL job runs the full suite and migration tests separately; both are green in run `48830634371`.

### Frontend

**88 passed in 20 files** (Vitest). `npm run lint`, `npm run typecheck` and `npm run build` are clean; production homepage/EN/CS checks pass. No frontend application files were changed in this phase; the phase is API-focused.

### Real HTTP integration test

A live integration script was run against a fresh SQLite database with uvicorn on `127.0.0.1:8011`, exercising the real HTTP endpoints rather than unit mocks. It created two Creator accounts, a model, uploaded a 134-byte STL as primary, a 584-byte 3MF as source and a 108-byte GLB as preview, replaced the primary, downloaded owner/public files, checked draft/public revocation, deleted the last primary, deleted a source file and tested cross-owner access. Key output:

```text
UPLOAD_OK purpose=primary id=1 format=stl size=134
UPLOAD_OK purpose=source id=2 format=3mf size=584
UPLOAD_OK purpose=preview id=3 format=glb size=108
PRIMARY_SWAP_OK current= 4 superseded= 1
OWNER_DOWNLOAD_OK id= 1 sha256= d74cb40deec3197c4dfbe43cd8fe31d14e737e67b808b1d5e958afaa4d4e4078
OWNER_DOWNLOAD_OK id= 4 sha256= a42fbca14326cfa7cd64c020f880848d1b216c259ffee319c51b5022ff41072b
PUBLIC_DETAIL_OK files= 4
PUBLIC_DOWNLOAD_OK url= /api/models/live-integration/files/4/download sha256= a42fbca14326cfa7cd64c020f880848d1b216c259ffee319c51b5022ff41072b
PUBLIC_PREVIEW_OK url= /api/models/live-integration/files/4/preview
DRAFT_NOT_PUBLIC_OK
LAST_PRIMARY_DEMOTE_OK
DELETE_SOURCE_OK remaining= 3
CROSS_OWNER_404_OK
MODEL_CLEANUP_OK
LIVE_INTEGRATION_OK
```

The integration run used the committed implementation at `ac8bf17`; it is a manual live check, not a pytest suite (it needs a running server and disposable storage).

### Docker

The local Docker CLI could not access the daemon (`permission denied` on `/var/run/docker.sock`, socket owned by root), so Docker was validated by the CI job rather than locally. CI built `formnexa-api:ci`, ran it against PostgreSQL 17 with migrations, and verified `/healthz` plus 4 public models and anonymous `/api/models/me` → 401. All Docker steps are green.

### CI

GitHub Actions run **`48830634371`** for commit `ac8bf17c02835e1617574c71da6c3d14812625a1` is green for all four jobs:

- Backend (Python) — SQLite suite (job `150143778246`, success)
- PostgreSQL 17 — full suite plus migration tests (job `150143777671`, success)
- Frontend (Next.js) — tests, lint, typecheck, production build, homepage checks (job `150143778454`, success)
- Docker (API image) — build, PostgreSQL 17 migration, health and data checks (job `150143778334`, success)

No job failed or was skipped at the job level.

## Files

New API:
- `apps/api/app/db/alembic/versions/0008_model_files_storage.py`
- `apps/api/app/services/model_files.py` (upload/stream/validate/quota/delete/lifecycle)
- `apps/api/app/services/model_dto.py` (owner/public file DTOs)
- `apps/api/tests/test_model_files.py` (24 tests)

Modified API:
- `apps/api/app/api/models.py` (owner/public routes and publish rules)
- `apps/api/app/db/models.py` (`ModelFile.storage_key`, quota lock model)
- `apps/api/app/schemas/models.py` (file DTOs/validation)
- `apps/api/app/services/asset_validation.py` (content-derived format/MIME and 3MF ZIP checks)
- `apps/api/app/services/model_lifecycle.py` (publish requires current primary; last-primary demotion)
- `apps/api/app/services/storage.py` (opaque keys, bounded streaming, atomic blob handling)
- `apps/api/app/core/config.py` (new storage/quota settings)
- `apps/api/tests/conftest.py` (storage/DB fixtures)
- `apps/api/tests/test_migrations.py` (0008 coverage)
- `apps/api/tests/test_project_assets.py` (legacy regression)

Docs:
- `docs/ARCHITECTURE.md`
- `docs/DATABASE.md`
- `docs/SECURITY.md`
- `docs/ROADMAP.md`
- `docs/PHASE_1.8B_REPORT.md` (this report)

Commit `ac8bf17` contains 18 files: 2,215 insertions and 193 deletions.

## Known limitations

- No Creator Studio upload UI, browser E2E or real 3D viewer changes; those are later phases.
- No thumbnails, 3D conversion, malware/virus scanning, signed URLs, S3/object storage or asynchronous scan queue.
- No version history beyond primary replacement; superseded rows remain but are not a full versioning/audit workflow.
- Legacy `storage_path` rows are not migrated to `storage_key` and are not served by the new routes; they remain metadata-only/legacy.
- Unlisted direct URL is an intentional policy, not protection against a leaked link.
- Quota is account-wide and shared with ProjectAsset bytes; a model upload can fail closed when the account is full.
- Local Docker daemon access was unavailable; Docker validation relies on CI. No production deployment, load test, backup drill or browser E2E was performed.
- No malware scanning is claimed; this is a deliberate limitation, not a false feature.

## Remaining technical debt

1. Add owner UI upload flow and client error mapping for quota/413/409/404.
2. Add thumbnail generation and GLB preview behavior in the existing viewer.
3. Add malware scanning only with a real integration; otherwise keep it explicitly unsupported.
4. Add signed URLs/object storage if the deployment outgrows a local filesystem root.
5. Add migration backfill/verification for legacy `storage_path` rows if legacy files must be served.
6. Add audit events for upload/delete/primary replacement if audit completeness is required.
7. Add browser E2E and load/soak tests for concurrent quotas and large uploads.

## Handoff status

- Implementation commit `ac8bf17` is pushed to `main`.
- CI run `48830634371` is green for Backend, PostgreSQL 17, Frontend and Docker.
- Real HTTP integration upload/download/lifecycle test passed.
- Report path: `docs/PHASE_1.8B_REPORT.md`.
- PHASE 1.8C has not been started.