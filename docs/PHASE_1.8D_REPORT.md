# PHASE 1.8D — Public Model Experience & Library Integration

**Status:** implemented, committed as `ec214d8` and verified by GitHub Actions run `48894743464` (all four jobs green). This report commit records the verification; PHASE 1.9 has not started.

**Scope:** connect the Creator workflow to the public library so published GLB/GLTF models can be discovered, opened, inspected and downloaded by visitors. This phase does not add model conversion, thumbnails, malware scanning, signed URLs/S3 storage, marketplace, AI or full Creator Studio features.

## What was implemented

### API — public list author metadata and safe public URLs

- `GET /api/models` and `GET /api/models/{slug}` now include `author_slug` when the author has a creator slug. This is an additive field; existing public fields and visibility rules are unchanged.
- The public DTOs remain allowlisted. They still exclude storage keys, filesystem paths, checksums, owner ids, internal file purposes and session data.
- Existing 1.8B delivery behavior is retained: public detail accepts published public/unlisted models; draft/private/foreign models return 404; unlisted models are direct-URL reachable but absent from public listings; every download/preview re-checks the current model status/visibility.
- New regression coverage verifies:
  - public GLB detail exposes safe preview/download URLs and `author_slug`;
  - public STL-only model downloads but has no 3D preview;
  - unpublish revokes public preview/download while owner access still works;
  - the unpublished slug is absent from the public list;
  - no storage metadata leaks in public JSON.

### Web — public model detail

- `/models/[slug]` and `/cs/models/[slug]` now render a real 3D viewer when `preview3d.url` exists and the format is GLB/GLTF, using the existing `@google/model-viewer` component.
- The viewer opens directly for public models instead of hiding behind an “Open 3D preview” action.
- When no GLB/GLTF preview is available, the page falls back to the existing media/thumbnail treatment instead of pretending a 3D preview exists.
- The file table shows a safe download action and a separate preview link when those public URLs are available.
- Author name links to `/creator/{author_slug}` when the author has a slug; legacy authors without a slug remain plain text.
- EN/CS labels cover download, preview, unavailable preview and the updated preview note.
- The layout remains responsive and keeps the existing metadata, license, file and error states.

### Browser E2E

- Added `apps/web/e2e/public-workflow.spec.ts` and `playwright.config.ts`.
- Test 1 covers Explore → public model detail → Czech detail navigation.
- Test 2 covers a configured published GLB model: model viewer loads, download link is present, creator link is present and no viewer error is shown.
- The E2E suite is optional for environments that provide a public URL and a GLB model:
  - `E2E_BASE_URL` defaults to `http://127.0.0.1:3000`;
  - `E2E_GLB_MODEL` enables the GLB/download/creator assertion.
- Vitest explicitly excludes `e2e/**`, so unit tests and browser tests remain separate.

## Tests and local verification

### Backend

Full SQLite suite: **217 passed, 1 skipped** (218 collected; the skip is the PostgreSQL marker). This includes the new public-detail, no-preview, unpublish-revocation and safe-URL tests.

Existing 1.8B coverage remains green, including unlisted direct access, private/draft 404, DTO isolation and upload/file lifecycle.

### Frontend

- `npm test`: **104 passed in 23 files**.
- `npm run typecheck`: clean.
- `npm run lint`: clean, 0 warnings.
- `npm run build`: clean, all routes generated.
- Vitest config excludes `e2e/**`; browser specs are not mistaken for unit tests.

### Real browser E2E

Run against a production `next start` instance on port 3001 with `API_BASE_URL=http://127.0.0.1:8000`:

- `E2E_BASE_URL=http://127.0.0.1:3001 E2E_GLB_MODEL=e2e-triangle npx playwright test e2e/public-workflow.spec.ts`
- **2 passed**.

The GLB fixture used a valid exported triangle GLB. The minimal `_glb()` fixture in API tests is intentionally a structural GLB for API contract tests, not a browser-presentable scene.

### Security/permission checks

- Public list/detail responses were checked for storage keys, paths, checksums and owner metadata.
- Draft/private/foreign models still return 404 through the public API.
- Unpublish revokes public preview/download in the API tests.
- The browser E2E uses the public page only; no authenticated owner flow is required.

## Files

- API: `apps/api/app/api/models.py`, `apps/api/tests/test_model_files.py`.
- Web: `apps/web/components/pages/model-detail-page.tsx`, `apps/web/components/viewers/model-3d-block.tsx`, `apps/web/lib/api.ts`, `apps/web/lib/i18n/dictionaries.ts`, `apps/web/app/models/[slug]/page.test.tsx`.
- E2E: `apps/web/e2e/public-workflow.spec.ts`, `apps/web/playwright.config.ts`, `apps/web/vitest.config.mts`, `apps/web/package.json`, `apps/web/package-lock.json`.
- Docs: `README.md`, `docs/ROADMAP.md`, `REPORT.md`, this report.

## Known limitations

- No model conversion: STL/3MF files do not get a fake 3D preview.
- No thumbnail generation, malware scanning, signed URLs, S3/object storage or model versioning.
- The optional Playwright suite is not wired into the existing CI workflow; it is run locally against a seeded public model. CI covers the existing backend/frontend/Docker jobs.
- `local-projects/` is an untracked local user archive and is intentionally not committed.
- No production deployment, load test, backup drill or accessibility audit was performed in this pass.

## Remaining technical debt

1. Wire the optional public GLB E2E into CI with a seeded model/account strategy.
2. Add thumbnail generation and richer GLB preview behavior if the library grows.
3. Add audit events for public download/preview if abuse monitoring is required.
4. Add accessibility/keyboard audits for the file actions and viewer states.
5. Revisit API DTO growth: `author_slug` is additive, but a stable public schema/version should be documented before broader consumers.

## Commit / CI

- Implementation commit: `ec214d8a5355fc980cc2345983e49c7392a9032a` (`ec214d8`) on `main`.
- GitHub Actions run: `48894743464` — https://github.com/Hacktor1/FORMNEXA/actions/runs/48894743464 — conclusion `success`; all four jobs green: Backend (Python), PostgreSQL 17, Frontend (Next.js) and Docker (API image).
- This report is updated in a follow-up docs commit after the green run; it does not change runtime behavior.