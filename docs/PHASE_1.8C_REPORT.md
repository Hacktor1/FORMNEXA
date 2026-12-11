# PHASE 1.8C — Creator Model Workspace

**Status:** implemented, committed, pushed and verified on GitHub. The phase is ready for independent review; PHASE 1.9 has not started.

**Implementation commit:** `05bdc89170157ed0c33c1e943b1c8f2bef4e8cf2` (`05bdc89`)  
**Branch:** `main`  
**CI run:** `48883204853` — https://github.com/Hacktor1/FORMNEXA/actions/runs/48883204853  
**CI result:** success for all four jobs — Backend (Python), PostgreSQL 17, Frontend (Next.js) and Docker (API image).  
**Verification date:** 2026-12-11 (Europe/Prague).

## Scope

PHASE 1.8C turns the PHASE 1.8B owner API into a usable Creator workspace for 3D models. It adds a responsive, EN/CS model list with filters and pagination, create/edit forms, owner file management (upload, preview, delete), primary-file selection, publish/unpublish, and links from the workspace home. It builds on the existing 1.8B upload/storage/public-delivery API; this phase does not add a second backend or change the public model contract.

Explicit non-goals: a complete Creator dashboard, browser E2E, real-device testing, malware scanning, thumbnails, 3D conversion, signed URLs/object storage, model versioning beyond primary replacement, roles/collaborators and production deployment. Publishing remains fail-closed without a valid current primary.

## What was added

### Creator workspace UI

- `/workspace/models` and `/cs/workspace/models` — owner list with status filter (draft/published), visibility filter (private/unlisted/public), 12-per-page pagination, filtered/first-run/out-of-range/empty/error states, and links to edit each model. Published public models also link to the public page; drafts/private do not.
- `/workspace/models/new` and `/cs/workspace/models/new` — create form with title, optional slug, description, category and license.
- `/workspace/models/[slug]/edit` and `/cs/workspace/models/[slug]/edit` — edit form plus file manager and publish panel.
- `ModelWorkspaceEditor` — keeps model state in sync after create/update/publish/unpublish/upload/delete and redirects after create to the edit page.
- `ModelForm` — create/update with catalog lookup, trim/normalization, client error mapping for 401/409/422 and a generic save error.
- `ModelFileManager` — upload with XHR progress, format/size preflight, primary/source/preview purposes, current/superseded badges, download links, GLB preview, delete confirmation, and localized error mapping. Uploads go through the existing owner endpoint; files are validated server-side.
- `ModelPublishPanel` — publish with public/unlisted visibility, disabled without a valid current primary, unpublish, status badge and localized notices.
- `apps/web/app/api/models/me/[...path]/route.ts` — streaming BFF proxy for owner routes, preserving multipart boundaries, the session cookie and CSRF header. It does not trust the client for ownership or visibility.
- Workspace home now links to the new model list and create action.

### Client/server API

- `lib/api.ts` — typed owner list/detail/file DTOs, `ModelSummary`, `ModelListResponse` and `OwnerModelDetail`.
- `lib/client-api.ts` — list/create/update/publish/unpublish/delete/list files/delete file and XHR upload with progress and `ApiError` mapping.
- `lib/server-api.ts` — server-side owner model/list/file access using the session cookie and CSRF token; ownership is derived server-side.
- `lib/i18n/dictionaries.ts` — EN/CS labels for the workspace, filters, statuses, visibility, files, upload/delete/publish flows, pagination and empty/error states.

### Tests and fixes

- New `WorkspaceModelsPage` tests: English filters/pagination, Czech UI, filter persistence, filtered empty, first-run empty, out-of-range page, API error, and public/private links.
- New `ModelWorkspaceEditor` tests: create vs edit, file list/current/superseded, and disabled publish without a current primary.
- New `model-client.test.ts`: create/update trimming/null normalization, DELETE with CSRF, XHR upload form/progress, and 413 error mapping.
- `app/models/[slug]/page.test.tsx` fixture updated with the new required `status` field.
- `test_model_ownership.py` now assigns a deterministic next `model_files.id` instead of hardcoding `1`, and adds orphan cleanup in the autouse fixture. This prevents seed-owned file ids from leaking between tests.

## API and security behavior

Owner routes require a verified session with an active Creator profile; mutations additionally require a matching `X-CSRF-Token`. The owner id is never accepted from the request. Foreign/missing owner routes return 404, not 403. The public API only returns published public/unlisted models; unlisted models are directly reachable but absent from lists. Draft/private models never appear publicly. Publishing requires a description and a current supported primary (STL/3MF/GLB); deleting the last current primary demotes the model to draft/private. Public DTOs are allowlisted and exclude storage paths, checksums, storage keys, owner ids, internal file metadata and session data.

The 1.8B upload path remains the enforcement boundary: content-derived format/MIME, bounded streaming, per-file/account quotas, one current primary, atomic blob handling and server-side permission checks. The new BFF proxy forwards the browser request but does not relax those checks.

## Tests and verification

### Backend — SQLite

Full suite: **214 passed, 1 skipped** (215 collected; the skip is the PostgreSQL marker). This includes 22 ownership/lifecycle tests covering:

- anonymous mutations 401; missing CSRF 403 on create/update/publish/unpublish/delete;
- cross-owner read/update/delete/publish/unpublish 404;
- draft/private never public; published public appears in lists and direct detail;
- published unlisted direct but not listed; unpublish revokes public access;
- publish without description/primary returns 409; already-published returns 409;
- owner delete; legacy public seeds remain public and non-editable;
- public DTO allowlist and exclusion of file storage metadata;
- owner file DTO exposes purpose/current/MIME while public DTO does not.

Local note: this shell had `EMAIL_MODE=console_file` from earlier live testing. That ambient value made four auth tests expect the default `none` sender to fail; the full API suite was rerun with `EMAIL_MODE=none` and passed. CI runs with clean defaults and is green.

### Backend — PostgreSQL 17

CI PostgreSQL job runs the full suite plus migration tests with `TEST_DATABASE_URL`; **215 passed** (PostgreSQL job). This is independent of the local SQLite run.

### Frontend

**102 passed in 23 files** (Vitest), including the new workspace/editor/client tests. `npm run lint`, `npm run typecheck` and `npm run build` are clean; the production build includes all `/workspace/models` and `/cs/workspace/models` routes, and the homepage EN/CS checks pass.

### CI

GitHub Actions run **`48883204853`** for commit `05bdc89170157ed0c33c1e943b1c8f2bef4e8cf2` is green for all four jobs:

- Backend (Python) — SQLite suite (job `150329944198`, success)
- PostgreSQL 17 — full suite plus migration tests (job `150329944554`, success)
- Frontend (Next.js) — tests, lint, typecheck, production build, homepage checks (job `150329944446`, success)
- Docker (API image) — build, PostgreSQL 17 migration, health and data checks (job `150329944505`, success)

No job failed or was skipped at the job level. A Node.js 20 deprecation annotation is informational, not a failure.

## Files

New UI/API adapter files:

- `apps/web/app/workspace/models/page.tsx`
- `apps/web/app/workspace/models/new/page.tsx`
- `apps/web/app/workspace/models/[slug]/edit/page.tsx`
- `apps/web/app/cs/workspace/models/page.tsx`
- `apps/web/app/cs/workspace/models/new/page.tsx`
- `apps/web/app/cs/workspace/models/[slug]/edit/page.tsx`
- `apps/web/app/api/models/me/[...path]/route.ts`
- `apps/web/components/pages/workspace-models-page.tsx`
- `apps/web/components/models/model-workspace-editor.tsx`
- `apps/web/components/models/model-form.tsx`
- `apps/web/components/models/model-file-manager.tsx`
- `apps/web/components/models/model-publish-panel.tsx`

Tests and support:

- `apps/web/components/pages/workspace-models-page.test.tsx`
- `apps/web/components/models/model-workspace-editor.test.tsx`
- `apps/web/lib/model-client.test.ts`
- `apps/web/app/models/[slug]/page.test.tsx`
- `apps/api/tests/test_model_ownership.py`

Modified support:

- `apps/web/components/pages/workspace-page.tsx`
- `apps/web/lib/api.ts`
- `apps/web/lib/client-api.ts`
- `apps/web/lib/server-api.ts`
- `apps/web/lib/i18n/dictionaries.ts`

Commit `05bdc89` contains 22 files: 2,940 insertions and 3 deletions.

## Known limitations

- No browser E2E or real-device testing; client upload behavior is covered by Vitest with an XHR mock, not a real browser upload.
- No malware/virus scanning, thumbnails, 3D conversion, signed URLs, object storage, asynchronous scan queue or full model versioning.
- No production deployment, load/soak test, backup drill or accessibility audit.
- The unlisted direct URL is an intentional policy, not protection against a leaked link.
- Quota is account-wide and shared with ProjectAsset bytes; uploads can fail closed when the account is full.
- `local-projects/` in the working tree is a local user archive and is intentionally not committed.
- No false claims: unsupported formats, quota/oversize and scan behavior are handled or explicitly not claimed, not silently advertised.

## Remaining technical debt

1. Add browser E2E for upload progress, primary replacement, publish/unpublish and Czech/English navigation.
2. Add thumbnail generation and richer GLB preview behavior in the existing viewer.
3. Add audit events for upload/delete/primary replacement/publish if audit completeness is required.
4. Add signed URLs/object storage only if the deployment outgrows the local filesystem root.
5. Add load/soak tests for concurrent quotas and large uploads.
6. Add a migration/backfill check for legacy `storage_path` rows only if legacy files must be served.
7. Add accessibility and keyboard-only audits for the new filters/file controls.

## Handoff status

- Implementation commit `05bdc89` is pushed to `main`.
- CI run `48883204853` is green for Backend, PostgreSQL 17, Frontend and Docker.
- Full API suite is green on SQLite (`EMAIL_MODE=none`) and PostgreSQL 17; frontend is 102/102.
- Report path: `docs/PHASE_1.8C_REPORT.md`.
- PHASE 1.9 has not been started.