# FORMNEXA — Roadmap

**Status legend:** ✅ implemented and verified · 🟧 planned (not implemented) · ⬜ later / long-term / directional.
**Scope:** this roadmap is a planning document. It does not authorize implementation, and no dates are promises. Stages can overlap in discovery and research; implementation should not skip an earlier exit criterion.

> **Directional, not a delivery schedule.** FORMNEXA is expanding from a 3D model library into a global DIY ecosystem. The stages below describe the order in which capabilities should become real, not a commitment to ship them on a particular date.

---

## Current project status

**Repository state** — Stage 1 includes EN/CS discovery, accounts and settings, creator profiles, owned project and model drafts, uploads, ClamAV quarantine, publishing and controlled downloads. Clean GLB files support interactive previews.

Stage 2 includes immutable project releases, licensed forks, creator follows, private notifications, discussions, collections, moderation, aggregate activity, account export and removal. Stage 3 includes revision-specific BOMs, CSV mapping, selected KiCad and Intel HEX files, component discovery and release-linked guides. Stage 4 includes browser-based assemblies, resizing, limited block operations, STL and GLB export, private working copies and explicit release review. AI inference remains disabled. Public release readiness remains under review.

**Historical implementation milestones** (test counts refer to each phase)

- ✅ **PHASE 0 — foundation:** FastAPI API + Next.js App Router, PostgreSQL 17 in Docker / SQLite locally, Alembic migrations, seed data, production configuration guards, Docker/compose, CI.
- ✅ **PHASE 1 — model library:** design system, homepage, Explore with search/category filters and pagination, reusable model cards.
- ✅ **PHASE 1.2 — model detail, 3D slot, pagination:** `/models/[slug]` detail page, API detail endpoint with 404 handling, file metadata, a prepared `@google/model-viewer` 3D slot (no real files; `preview3d.url` is `null`), `total`/`count` pagination, 404/error/empty states.
- ✅ **PHASE 1.2.1 — audit hardening:** public API visibility filtering, detail 404-vs-error flow, 3D listener lifecycle, corrected search metadata, regression tests.
- ✅ **PHASE 1.3 — localization:** English default + Czech `/cs`, locale routing, shared catalogs, localized `<html lang>`/metadata with canonical and hreflang alternates, `Intl` date/number/file-size formatting, Czech CLDR pluralization and a language switcher that preserves path/query. Model content is not translated.
- ✅ **PHASE 1.3.1 — brand cleanup and ecosystem positioning:** all occurrences of the incorrect uppercase brand spelling were corrected to the canonical name; the homepage eyebrow/lead, footer description/phase/copyright and home metadata now describe the current 3D model library plus the broader DIY project ecosystem, without claiming implemented PCB/firmware/AI features. Regression tests assert the correct spelling and the broader positioning. No authentication, database or product capability was added.
- ✅ **PHASE 1.4 — authentication foundation:** migrations `0002_auth` and `0003_sessions` add `users`, `sessions`, `auth_tokens` and `auth_audit_events`; `app/api/auth.py` adds register, login, logout, session, password change/forgot/reset and e-mail verification; sessions are opaque hashed cookies with sliding/absolute expiry and CSRF on cookie mutations; reset/verification tokens are single-use and hashed; passwords are Argon2id; login/registration/reset responses are generic; rate limits and audit events are in place. No content ownership, roles, profiles, uploads or write endpoints.
- ✅ **PHASE 1.4.3 — authentication blockers & CI completion:** Argon2 is a pinned runtime dependency in `pyproject.toml` and every lockfile, with clean-install and Docker dependency verification; login rejects `email_verified_at IS NULL` with `403` and no session while preserving the generic `401` for unknown/wrong password; sessions are independent across devices, logout revokes only the current session, password reset revokes all, password change revokes every session and issues a fresh current session, and idle/absolute expiry are enforced and tested; CSRF is enforced on both password-change paths; production `NullEmailSender` registration fails with `503`; the frontend shows the verification-required state and offers a resend action; the PostgreSQL migration test runs in its own independent CI job; CI lockfile, backend SQLite, PostgreSQL 17, frontend, lint/typecheck/build and Docker API health checks are wired. Current local suite: backend **146 passed, 1 skipped** (147 collected) and frontend **42 passed** in 11 files. No content roles, collaborators, uploads or full Studio workflows.
- ✅ **PHASE 1.5.1 — creator identity and project ownership:** migration `0004_creators_projects` extends `authors` with nullable unique `slug`, `website` and unique nullable `user_id` (one profile per account) and adds `projects` with `owner_user_id`, `creator_author_id`, `status`/`visibility` checks and a nullable `upstream_project_id` self-FK, plus `id_sequences`. API: `POST/PATCH /api/creators[ /me]`, `GET /api/creators/{slug}`; `POST/GET /api/projects`, owner `GET/PATCH/DELETE /api/projects/me/{slug}`, explicit `POST /publish` and `/unpublish`, and public `GET /api/projects` + `/api/projects/{slug}`. New projects are private drafts; public listing requires published + public/unlisted; private/draft and foreign accounts get 404, unlisted is hidden from listing but direct-URL reachable; ownership is SQL-scoped by session `owner_user_id`; public DTOs exclude email/user ids/sessions. Frontend adds `/creator/[slug]`, `/creator/edit`, `/workspace`, `/workspace/projects/new`, `/workspace/projects/[slug]/edit`, `/projects` and `/projects/[slug]` plus `/cs` mirrors, server/client API clients, a same-origin proxy, empty states and status/visibility badges. Tests cover ownership, cross-account 404, private/draft isolation, unlisted behavior, publish/unpublish, slug uniqueness, forged fields and public DTO key isolation. Local suite: backend **146 passed, 1 skipped** (147 collected), frontend **42 passed**.
- ✅ **PHASE 1.5.2 — secure project asset upload and delivery:** migration `0005_project_assets` adds metadata-only asset rows (owner/project/status checks, order, MIME, size, SHA-256, original name) with files in a local `AssetStorage` root outside the web root, never in PostgreSQL. Validation is content-based (magic bytes, allowlist, 50 MB file / 1 GB account quotas), 3MF is checked as a ZIP without extraction, and DELETE removes metadata plus storage best-effort. API: owner `GET/POST/PATCH/DELETE /api/projects/me/{slug}/assets` with CSRF; public `GET /api/projects/{slug}/assets` plus download/preview that re-checks the project's current status/visibility; private/draft assets are never public and foreign accounts get 404. Frontend adds the workspace asset manager, public gallery, EN/CS keys and 16 backend/1 frontend regression tests. Full suite: backend **162 passed, 1 skipped** (163 collected), frontend **44 passed** in 12 files; PostgreSQL 17 full suite and migration job, Docker build/health and frontend checks are green in CI run `48365863154`.
- ✅ **PHASE 1.6 — Project Experience & Creator Workspace:** workspace Draft/Published and status/visibility filters with real `fetchMyProjects` data; project creation/edit/asset actions and first-run/filtered/empty/error states; public project detail with creator identity, description, metadata, asset gallery/downloads and owner-only actions; public creator profiles with published-only project counts/lists and empty states; Explore model/project tabs, real project search, content-type filters and URL-preserving pagination; `/projects` content-type filtering. API remains the existing owner/public contracts, with an integration test proving public creator profiles expose only the seven safe fields and only published public/unlisted projects. EN/CS catalogs cover every new string; tests cover workspace filters/pagination/empty/error, Explore project view/content types/empty/error, `/projects` content-type filtering, creator/project isolation, and existing detail/asset visibility. Local suite: backend **167 passed, 1 skipped** (168 collected), frontend **88 passed** in 20 files; lint/typecheck clean. CI run `48432964348` is green for PostgreSQL 17, Docker API image, Frontend and Backend jobs.
- ✅ **PHASE 1.8A — model ownership & lifecycle API:** migration `0007_model_ownership_lifecycle` adds nullable `models.owner_user_id` (FK users, ON DELETE CASCADE), constrained `status`/`visibility`, indexes, and `model_files.mime_type`/`purpose`/`is_current`/`superseded_at` with a purpose check and current/superseded consistency check; it backfills legacy models as published/public with NULL ownership and defaults new rows to draft/private. API: owner `POST/GET /api/models/me` (with `q`, `status`, `visibility`, `category`, `limit` and `offset`), `GET/PATCH/DELETE /api/models/me/{slug}`, `POST /api/models/me/{slug}/publish` and `/unpublish`; every mutation requires a verified session and CSRF, ownership is part of the SQL predicate, foreign owners get 404, and new models start draft/private. Public listing/search only returns published/public models; public detail returns published public/unlisted; drafts/private and foreign models return 404. Publishing requires title/description and a current primary 3D file and returns 409 otherwise, so there is no fake upload path. Tests cover anonymous/no-Creator/forged-owner/CSRF/cross-owner/draft leakage/published public/unlisted/unpublish/incomplete publish/legacy immutability/public DTO isolation/owner-list filters and SQLite+PostgreSQL migrations.
- ✅ **PHASE 1.8B — model file upload & storage API:** migration `0008_model_files_storage` adds `model_files.storage_key` (opaque, unique), `uq_model_files_storage_key`, `uq_model_files_one_current_primary` (unique partial for one current primary), `quota_locks` (`user_id` PK, `updated_at`), a `model_files` sequence row and a legacy newest-primary backfill; the ORM adds opaque storage keys alongside SHA-256/size/MIME/purpose/current metadata. API: owner `POST/GET /api/models/me/{slug}/files?purpose=primary|source|preview` and `DELETE /api/models/me/{slug}/files/{file_id}`, plus public `GET /api/models/{slug}/files/{file_id}/download` and `/preview`. Uploads stream to a random server-side key with bounded chunks and a read-time size cap, magic/content-derived MIME/format, SHA-256/size, 50 MiB file/1 GB account quotas and a per-user lock; 3MF is inspected as an in-memory ZIP with traversal and compressed/model-XML limits; primary replacement marks the old row superseded before inserting the new row; deleting the last current primary demotes the model to draft/private. Public delivery is re-authorized per request (published public/unlisted only, owner for any owned model) and returns 404 otherwise; public DTOs omit storage keys/paths/checksums. Tests cover all formats, fake MIME/content, size/quota/concurrency races, primary swap, rollback/blob cleanup, deletion/last-primary demotion, publish without primary, cross-owner/private/draft/unlisted access, public DTO isolation, legacy invalid primary and 3MF traversal/compressed limits, plus SQLite+PostgreSQL migrations and a commit-failure atomicity case. Local suite: backend **214 passed, 1 skipped** (215 collected) on SQLite and **215 passed** on PostgreSQL 17; frontend **88 passed**, lint/typecheck/build clean; Docker image built and healthy against PostgreSQL 17 with 4 public models. Full CI verification is recorded in `docs/PHASE_1.8B_REPORT.md`; GitHub Actions run `48830634371` is green for Backend, PostgreSQL 17, Frontend and Docker.
- ✅ **PHASE 1.9B — critical upload security remediation:** F-01 and F-02 from the 1.9A audit are fixed. Project assets and model files share one per-account quota behind a database-backed `quota_locks` row, with an in-transaction re-check and blob cleanup on failure. A pure ASGI middleware caps the whole multipart request by actual streamed bytes before multipart parsing, handling missing/lying/conflicting `Content-Length` and chunked requests with HTTP 413; the generic Next.js proxy streams uploads with `duplex: "half"` instead of `request.text()`/`arrayBuffer()`. New regression tests cover concurrent asset-only and asset+model uploads, chunked/no-`Content-Length`, oversized and lying `Content-Length`, small valid uploads, rollback/blob cleanup and proxy streaming. Local results: backend SQLite **224 passed, 1 skipped** (225 collected), PostgreSQL 17 **224 passed** plus the migration marker **1 passed**, frontend **105 passed in 24 files**, lint/typecheck/build clean, and a Podman Docker build/health smoke against PostgreSQL 17 (count=4). Full details and CI are in `docs/PHASE_1.9B_REPORT.md`. `local-projects/` remains untracked and unrelated.
- ✅ **PHASE 1.8D — public model experience and library integration:** public model details render the existing `@google/model-viewer` when `preview3d.url` is a GLB/GLTF preview, open it directly, fall back to the media/thumbnail treatment for STL/3MF without fake conversion, and show safe download/preview file actions. Author names link to `/creator/{author_slug}` when available; public list/detail responses expose additive `author_slug`; EN/CS copy covers download, preview and unavailable preview states. API tests cover public GLB detail, STL-only download, unpublish revocation of public preview/download, unlisted/list behavior and DTO isolation. A real-browser E2E covers Explore → detail → Czech and an optional configured GLB model with download/creator assertions. Local suite: backend **217 passed, 1 skipped** (218 collected), frontend **104 passed in 23 files**, typecheck/lint/build clean, and 2/2 Playwright tests pass against a production `next start` instance with a valid GLB fixture. See `docs/PHASE_1.8D_REPORT.md`.
- ✅ **1.9C and 1.10** — quarantine and scan recovery, account menu and settings, credential changes and session revocation. Audit follow-ups include private reports (0010), archive limits and restore tooling. Migration 0011 corrects CC permission metadata without reassignment.


The Projects page searches parts, manufacturers, descriptions, specifications and alternatives in batches of 20 public hardware projects. Only the latest matching, clean, non-deprecated release with recognized, unchanged forkable terms is displayed. Attribution and license stay visible. No supplier requests are made.

Structured guides now snapshot ordered steps, tools, duration, skill level, safety notes, references and optional board revision per release. Checkmarks last for the page session. Firmware target revisions are author declarations, not verified compatibility.

**What is not implemented**

- Automated model conversion and thumbnail generation, signed object storage and model versions.
- Step media and production specifications.

- Structured courses and advanced multi-creator collaboration.
- General mesh Booleans, multi-axis part rotation, PCB Studio, AI Design Assistant, marketplace/payments, manufacturing.
- Content translation/import: UI copy is localized, but model/project metadata and content remain in their source language.

**Current position** — Stage 4 Studio. The AI exit criterion remains open. PCB Studio is optional and deferred. Production release review is separate.

---

## Stage overview

| # | Stage | Core outcome | Status |
|---|---|---|---|
| 1 | Foundation & Model Library | Trustworthy publication and discovery | Local workflows verified, release review open |
| 2 | Creator Studio & Community | Creators can build, version and publish complete work; people can follow, discuss, collect and remix it | Core workflows implemented |
| 3 | DIY Ecosystem — PCB, electronics, components, firmware, documentation | Projects can represent and connect the full technical stack, not just 3D files | Manual BOM and hardware metadata implemented |
| 4 | FORMNEXA Studio & AI | Browser-based creation and AI assistance across asset types | ⬜ long-term / later |
| 5 | Marketplace | Creators can sell digital work with clear rights, pricing and payouts | ⬜ long-term / later |
| 6 | Manufacturing Network | Digital projects can be quoted and manufactured through separate production partners | ⬜ long-term / later |

Stages 3–6 are explicitly later. They depend on the core loop being real: someone can create, publish, discover and understand a project before the platform sells it or manufactures it.

---

## Stage 1 — Foundation & Model Library

**Goal:** make the existing catalog trustworthy, complete enough to prove the product, and ready for creators to publish their own work — starting with 3D models, then moving toward projects.

### 1.1 Completed

- FastAPI API with `/healthz`, `GET /api/models`, `GET /api/models/{slug}`, the PHASE 1.8A owner lifecycle routes under `/api/models/me`, and the PHASE 1.8B owner/public model file routes (`/api/models/me/{slug}/files`, `/api/models/{slug}/files/{id}/download`, `/preview`).
- Public catalogue read-only with `q` (slug/title/description), `category`, `limit` and `offset`, `total`/`count`, deterministic ordering and 404 for missing/non-public models; owner routes add create/list/read/update/publish/unpublish/delete for the session user's own models, plus owner file upload/list/delete and owner/public file download/preview for allowed states.
- Next.js App Router: homepage, `/explore`, `/models/[slug]`, 404 handling, loading/error/empty states.
- Design system, responsive layout, model cards, pagination, server-rendered native search form.
- A prepared 3D preview component using `@google/model-viewer`, mounted only when a real `preview3d.url` exists.
- Alembic migration `0001_init` with 5 authors, 6 categories, 5 licenses and 4 seed models; `model_files`, `collections` and `collection_models` are empty.
- Production guards for secrets/database passwords/CORS; non-root Docker image; CI with backend, frontend and Docker jobs.
- Documentation for the current architecture, schema and verification.

### 1.2 Capability review

**1.2.1 Accounts and access control**

- Registration, login/logout, password changes, session rotation, CSRF and owner access checks are implemented.
- Review distributed rate limits and operational audit retention before scaling.

**1.2.2 Creator publishing and storage**

- Owners manage drafts, files and publication in Workspace. Content licenses are displayed in English and Czech. Unknown terms grant no automatic fork permission.
- Validated uploads enter quarantine. Controlled delivery requires approved storage and a clean scan. Review object storage and recovery separately.

**1.2.3 Real 3D previews and file serving**

- Clean GLB files can be viewed in the browser. Missing or unavailable previews use a fallback.
- Automatic thumbnail generation remains planned.
- File metadata and checksums exposed without internal storage paths.

**1.2.4 Discovery growth**

- Better search (content fields, filters, sorting) as the catalog grows.
- Recommendations based on real signals, with explainability and no fake engagement.
- Collections/bookmarks for users; curated collections as a distinct concept if needed.
- Facets for license, file type, creator and other meaningful dimensions.

### Stage 1 exit criteria

- A creator can register, upload a project asset, publish a project, and a stranger can open it with a working public gallery/download and a visible preview; the model-library equivalent is later in Stage 1. A creator can also create a private model draft, list/read/update/delete it, publish it only when complete, and a stranger cannot see or modify it. Public API responses contain only public content; private/draft content is inaccessible without authorization.
- Project asset uploads are validated, stored outside the web root and served through a controlled route; abuse/rate-limit and ownership/CSRF behavior are tested.
- The English/Czech i18n path works for new UI, with dates/numbers/pluralization localized.
- Relevant backend, frontend and CI checks pass; documentation reflects what exists.

**Dependencies/risks:** storage and file serving before real previews; auth before writes; upload security before public sharing; i18n before a large second UI copy pass. Main risks are scope creep (building the whole ecosystem before the model loop works), upload/abuse risk and underestimating moderation.

---

## Stage 2 — Creator Studio & Community

**Goal:** turn a publishing endpoint into a creator practice and a community around it.

### Implemented Stage 2 slices

- Migration 0012 adds immutable publication snapshots, file manifests and attribution. The public project detail and editor expose release history in both languages.
- A signed-in creator can derive a private text draft from an eligible release. The chain retains the source creator, slug, version and terms. The creator chooses which eligible files to import. See [release semantics](PROJECT_RELEASES.md).
- Migration 0013 adds private creator follows. Workspace shows up to eight recently updated public projects for each page of twenty followed creators. Unlisted, draft and quarantined projects are excluded. No subscriber list is public.
- Migration 0015 adds public discussions, version-specific questions, replies and comment reports in the operator queue. The commenter or project owner can hide a thread.
- Migration 0016 adds private collections in Workspace and opt-in public collections on creator profiles. Model and project visibility and file safety are reevaluated at read time.
- Migration 0017 adds release comparisons, quota-counted archives, verified historical downloads and explicit licensed imports into private forks.
- Migration 0018 adds owner notes, release deprecation and restoration as a new public version.
- Migration 0019 adds private Workspace notifications for followed releases and discussions. Both categories default off. Disabling clears that category. The inbox checks current visibility and shows eligible items among the latest 50 deliveries. No mail or tracking.
- Migration 0020 adds filterable public suggestions, corrections and translations to moderated project threads. The projects directory lists the creators of current results. Contributions never edit a release automatically.
- Account settings supports password-confirmed metadata export (profile, owned content overview, comments, follows, collections and notification preferences) and clearing follows and notifications. Password-confirmed ZIP includes approved, digest-verified private, public and archived uploads. Its account.json records exclusions. Migration 0021 adds password-confirmed account erasure with retained attribution on independent copies. See SECURITY.md for residual records and retry handling.
- Workspace privately aggregates releases, public direct forks by others and visible root threads (including a contribution subtotal) for currently public projects. No visitor identifiers or tracking events. Moderation includes private reporter receipts, a filtered operator queue and reviewed outcomes. Automated publishing sanctions are not enabled.

### 2.1 Creator Studio

- A guided project creation flow: basic information first, advanced assets and options later.
- Asset management: add, replace, reorder, preview, delete; clear errors and recovery.
- Versions: draft changes, released versions, changelogs, rollback/deprecation.
- Publishing workflow: draft → review (if needed) → published → archived; visibility and license controls.
- Own dashboard: drafts, published, uploads, versions, basic analytics.
- Collaboration: invitations/roles can come later; start with single-creator ownership.

### 2.2 Creator profiles and social graph

- Public creator profiles: display name, avatar, bio, links, project list, maybe verified status.
- Following/followers, activity feeds (with privacy controls), creator discovery.
- Respectful privacy defaults: what is public, what is private, what is shareable.

### 2.3 Community features

- Comments and discussions on projects/versions; questions and answers; feedback.
- Collections and bookmarks: personal collections and curated collections.
- Remixes/derivative projects: clear parent/child links, attribution, license compatibility, a visible remix chain.
- Community contributions: suggestions, translations, corrections, moderate-scope submissions.
- Notifications for relevant activity (opt-in, configurable).

### 2.4 Trust, safety and moderation

- Reporting, moderation queues, policies, age/content rules where relevant.
- Abuse/spam prevention; rate limits; auditability.
- Clear attribution and license enforcement for remixes.
- Privacy controls and data deletion/export paths.

### Stage 2 exit criteria

- A creator can build a multi-asset project, version it, publish it and manage it in a workspace.
- Community members can follow, comment/ask, collect and remix a project with visible attribution and license compatibility.
- Moderation/reporting works, and analytics are privacy-respecting (aggregated, purpose-limited).
- The core public experience remains fast and accessible; no feature is announced that the backend does not support.

**Dependencies/risks:** depends on Stage 1 accounts/publishing. Community features increase moderation/abuse surface; remix attribution is a data-model and legal challenge, not just a UI feature. Collaboration/roles should be introduced only after the single-creator workflow is solid.

---

## Stage 3 — DIY Ecosystem: PCB, electronics, components, firmware, documentation

**Goal:** let a project represent the full technical stack, with assets that connect to each other and to the versions they describe. This is about **representation, import and linkage**, not building a full EDA suite.

### Available in the project editor

Open Electronics and BOM, enter a board revision, then add positions and parts. A row has a part number, optional manufacturer, placement references, quantity and an optional do-not-populate flag. Quantity includes unpopulated positions. Each reference must be unique across rows. Firmware identifiers require a target. Documentation stays in the author’s language.

Saving changes on a published public project creates an immutable release when file safety checks pass. Previous releases keep their own board records. Restoring a release also restores its hardware data. A release from before this feature has no board record. PCB and firmware identifiers are plain text. The separate project file manager accepts KiCad layouts (.kicad_pcb), schematics (.kicad_sch), footprints (.kicad_mod) and Intel HEX (.hex) up to 8 MiB each. Upload before releasing the hardware revision and check the file manifest. The manifest pins approved bytes and filenames alongside the BOM. Identifiers are not an automatic compatibility guarantee. Projects now searches public licensed BOMs. Release comparisons flag changes to files, board and firmware targets, parts and guides. Additional formats and automatic electrical verification are deferred.

The CSV preview supports single-line UTF-8 records with comma or semicolon delimiters, quoted values and up to 100 component rows (256 KiB). Map reference, part, quantity and DNP columns explicitly, optionally map manufacturer, review and replace form rows. Save separately after checking the board revision. The original CSV stays local. Example KiCad and Fusion headers are in apps/web/e2e/fixtures.

Each current or historical hardware record has a searchable component catalog. Matching manufacturer and part numbers share lifecycle, description, specification, proposed substitute and optional HTTPS datasheet. Fitted and DNP totals are separate. Values are creator-supplied and no supplier or datasheet service is queried automatically.

### 3.1 Project assets for the ecosystem

- PCB assets: schematic, layout, Gerbers/ODB++, BOM data, board 3D/mechanical data where available.
- Firmware assets: source, build configuration, target/board, binary, tests, notes; linked to a hardware/PCB revision.
- Component catalog: manufacturer, part number, description, datasheet link, specs, lifecycle status, substitutes.
- Documentation: datasheets, manuals, requirements, interface notes, safety documentation.
- Build guides: structured steps, tools, time, skill level, safety notes, media, linked components/parts.

### 3.2 Components and BOM

- A structured BOM tied to a project/PCB revision, with references, quantities, components and optional source BOM file.
- Component search/data quality, lifecycle status, datasheet links and alternatives.
- Clear separation between the catalog entry, the project's chosen part and the physical build.
- BOM-to-firmware-to-enclosure relationships where relevant (e.g. connector/mechanical interfaces).

### 3.3 Version compatibility and hardware revisions

- Firmware linked to a hardware/PCB revision; BOM linked to the PCB revision; guide linked to the project version; production spec (later) linked to the version.
- A “known-good bundle” concept: a released version where the inventoried assets are intended to work together.
- Compatibility metadata and warnings, not necessarily full EDA validation at launch.
- Clear handling of revisions: what changed, what is still valid, what must be re-checked.

### 3.4 Import and integration

- Import/integration with common tools where feasible (e.g. KiCad projects, PlatformIO/Arduino-style firmware projects), focusing on useful data extraction rather than a full IDE.
- Clear limits: proprietary formats, incomplete exports and unsafe files are handled with explicit errors.
- No claim of full EDA compatibility without testing.

### 3.5 Learn

**Guide discovery.** Learn (Návody) lists the latest current, non-deprecated guide on public projects with approved files. Search by project title and difficulty. Each page checks up to 12 releases and links to their original instructions. Tools, durations and notes come from authors. Presence of notes does not certify safety.

**Release guide links.** In the release history, Guides by release opens the matching instructions and focuses the selected guide. Share a URL ending in `#guide-v7` for the guide on release 7, or `#v7` for the release. The EN/CS switch preserves these anchors on project details. Access still depends on the project and release being visible.

- Electronics, PCB, firmware and practical-project education; guides linked to real projects.
- Safety and tooling information; progressive difficulty; community knowledge sharing.

### Stage 3 exit criteria

- A project can contain a PCB, firmware, an enclosure, a BOM and a build guide, all linked to the same project/version.
- The BOM resolves to components with datasheets and lifecycle data; the firmware names the hardware revision it targets; the guide names the version it applies to.
- A simple 3D-only project still works without any PCB/firmware/BOM/guide.
- Import/integration is tested on representative files, with explicit limits; no false claims of full EDA support.

**Dependencies/risks:** depends on Stages 1–2 and the project/version model. The hard parts are file-format interoperability, component data quality, firmware security, licensing and defining what “compatible” means without a full EDA toolchain. Stage 4 (PCB Studio) is separate and much later; Stage 3 is not a promise to build one.

---

## Stage 4 — FORMNEXA Studio & AI

**Goal:** give creators powerful creation tools inside the ecosystem — first an approachable 3D editor, then much more, with AI as an assistant rather than an autonomous author.

### 4.1 FORMNEXA 3D Studio

**First release.** In a draft, open the release walkthrough. Save an editable copy, add an STL or upload a GLB, check files and rights, choose visibility and save. In the workspace, open Preview on that project's card and review its saved audience and license. Only the owner can initiate publication. A public release requires clean files. Neither saving the private copy nor exporting a file publishes the draft.

**Resize part.** Set a target width, depth or height to scale proportionally about the base center. For a circular footprint, choose diameter on an elliptic cylinder. Review the resulting dimensions before applying. The result is editable and undoable. This is a one-time resize, not a persistent constraint.

**GLB export.** Export separated parts as a self-contained glTF 2.0 scene in metres, with Y up and one mesh per part. Upload GLB through project files for a release. Preserve assembly JSON or a private copy to edit parameters. GLB does not retain construction history.

**Private working copy.** The owner may save, load or remove one structured assembly per project (up to eight numeric primitives, version 1). It is part of the private data export. Saving checks the last loaded revision and does not change the public project, releases or forks. A conflict requires downloading the local JSON and loading the current server copy before replacing it. On a draft, Add STL to draft sends only the generated mesh through normal ownership, quota, quarantine, scan and approval checks. Publishing remains a separate action.

**Block operations.** Two overlapping, unrotated blocks on a 0.001 mm face grid support intersection, union and first minus second when the exact result fits one valid block. Other results are disabled. Undo restores both operands. Saving JSON stores the result, not the operation history.

**Spacing preview.** A local geometry rule arranges parts in number order along X with a 5 mm gap between rounded bounding boxes. Review coordinates before applying, or close the preview without changes. Undo restores the previous positions. This tool uses no model or provider.

**Local assembly editor.** Expand 3D Studio in a workspace project. Add up to eight blocks or 64-sided elliptic cylinders. Select in plan view or by number, edit dimensions and XYZ base center in mm, rotate about Z and align individual axes to part 1. The detail slider changes the camera. Undo/redo holds 50 edits in memory. Save version 1 assembly JSON before leaving (8 KiB import limit, legacy single parts accepted). STL uses millimetres by convention and separate shells. Touching or overlapping axis-aligned bounds block export even when actual objects might clear. Check in a slicer. Use project uploads and normal approval to release the file. No autosave, direct publishing, general mesh union or printability guarantee.

- Browser-based 3D modeling: primitives, transformations and precise dimensions, alignment, Boolean operations, parametric features, export to common 3D formats.
- Approachable, inspired by the simplicity of Tinkercad, but with its own identity and a path toward more advanced modeling.
- Project integration: create/edit a model in the context of a project, version it, preview it, publish it.
- Performance: responsive viewport, sensible defaults, progressive complexity, no dependency on a powerful local machine.

### 4.2 FORMNEXA PCB Studio (much later)

- Schematic design, PCB layout, component libraries, BOM generation, design rule checking, manufacturing-file export.
- This is a much larger, later-stage product with serious EDA, validation, licensing and support implications. It should not be bundled implicitly with Stage 3.
- Early work may be import/link/export rather than a full native editor.

### 4.3 AI Design Assistant

**Current scope.** No model or provider is enabled. Studio can prepare an opt-in local TXT review brief from selected geometry fields and an optional user note. The exact text is shown before download. Closing clears the form. No model inference, submission, automatic changes or publishing. Future inference needs explicit approval, clear terms and separate review.

- Help users understand, design, modify and document technical projects across multiple asset types, not only 3D models.
- Use cases: explain a project/asset, suggest improvements, draft documentation/guides, translate content, generate variants, check consistency.
- Human-in-the-loop: suggestions require review; no autonomous publishing; clear provenance and licensing for generated/remixed content.
- Cost, latency, privacy, model routing, evaluation and failure handling are first-class concerns.

### 4.4 Shared studio platform

- Consistent project/asset/version handling across tools; import/export; previews; permissions; publishing.
- Tools should feel like part of FORMNEXA, not disconnected downloads.

### Stage 4 exit criteria

- A novice can create a basic 3D part in 3D Studio and publish it through the normal project flow.
- The AI assistant can assist a real project with understandable, reviewable suggestions, and its limitations/licensing are clear.
- PCB Studio is explicitly later/optional; no dependency on it for the 3D/community/ecosystem path.
- Performance, accessibility and safety checks pass; AI outputs are not presented as verified engineering/legal advice.

**Dependencies/risks:** 3D Studio depends on Stage 1/3 asset and versioning work. PCB Studio is a much larger investment and should follow a clear EDA/partnership strategy. AI introduces correctness, cost, IP and trust risks; keep it assistive and evaluate it on real tasks before expanding scope.

---

## Stage 5 — Marketplace

See [release extensions](RELEASE_EXTENSIONS.md) for the nontransactional Stage 5 and 6 proposal.

**Goal:** let creators sell digital work with clear rights, fair pricing and a trustworthy purchase experience.

### 5.1 Digital products

- 3D models, complete projects, PCB designs, firmware/software, documentation and project bundles.
- Clear product editions and licensing: what is included, what may be modified, sold or used commercially.
- Bundles and project collections as a packaging concept.

### 5.2 Rights, ownership and attribution

- Licensing model aligned with the project/asset license data; per-product licenses where needed.
- Ownership/attribution, remix compatibility, takedowns/IP enforcement.
- Clear terms for buyers and creators; no ambiguity about what a purchase includes.

### 5.3 Pricing, payments and payouts

- Pricing in multiple currencies, localized presentation, tax/VAT/sales-tax handling.
- Payments, checkout, receipts, refunds, disputes, chargebacks and creator payouts.
- Fraud/abuse controls, seller verification/KYC where required, and clear fee structure.
- Currency planning using ISO 4217 and minor units; tax/legal review before launch.

### 5.4 Trust and marketplace operations

- Reviews/ratings (with anti-abuse), seller verification, dispute resolution.
- Product discovery that does not compromise the community/learning experience.
- Analytics for creators that are privacy-respecting and actionable.

### Stage 5 exit criteria

- A creator can list a digital product, set a license/price, complete a sale, receive a payout and provide a buyer with the correct downloaded files/license.
- Refund/dispute/fraud flows exist and are tested; tax/legal obligations are understood.
- Licensing and attribution are enforced, not just displayed.
- The marketplace is a separate, well-bounded capability; the core catalog/community experience still works without a purchase.

**Dependencies/risks:** depends on Stage 2 (creators/community) and a mature licensing model. Payments/tax/legal/fraud are high-complexity domains; do not build them before the product and rights model are stable. Marketplace incentives can conflict with community sharing; the policy must be explicit.

---

## Stage 6 — Manufacturing Network

**Goal:** connect selected digital projects to physical production through separate partners, without making the core library a factory control system.

### 6.1 Manufacturing specifications

- Process, material, quantities, tolerances, finishes, file requirements, packaging, compliance/quality notes.
- Optional per project/version; a project can be complete without a production spec.
- Clear separation from the core catalog: production data is a specialized extension, not a requirement for every asset.

### 6.2 Production areas

- 3D printing farms; PCB fabrication and assembly; laser cutting/engraving; CNC machining; electronics assembly; external manufacturing partners.
- Quotes, capacity, lead times, shipping and fulfillment.
- Partner quality/verification and clear liability/terms.

### 6.3 Ordering and fulfillment

- A path from project/quote to order, production, shipment and delivery, integrated with the marketplace where applicable.
- Quality checks, returns/exchanges and traceability where feasible.
- No printer management, CNC control or direct machine operation.

### Stage 6 exit criteria

- A project with a valid production specification can be quoted and ordered through a partner, with clear terms, liability and quality processes.
- The core library/community/learning experience remains independent of manufacturing availability.
- Manufacturing is opt-in and understandable: a user knows what is being made, by whom, at what cost and with what risk.

**Dependencies/risks:** depends on Stages 3–5 (ecosystem, tools/AI, marketplace/licensing). Quality, liability, logistics, IP, partner reliability and unit economics are hard. Manufacturing should remain separate from the core library; do not let it reshape the catalog/data model prematurely. No printer/CNC control now.

---

## Cross-cutting workstreams

These run alongside the stages, not as a separate late phase.

- **Global/i18n:** English default, Czech additional, future languages; locale routing; UI vs content language; dates/time zones; currency; RTL later; accessible language switching.
- **Security/privacy:** authentication/authorization, upload safety, safe file serving, rate limiting, secrets, audit, GDPR-style data rights, IP/licensing.
- **Accessibility/performance:** WCAG-oriented usability, keyboard/focus/contrast, reduced motion, Core Web Vitals, 3D/studio performance budgets.
- **Design system:** retain the dark technical identity; design tokens; reusable components; progressive disclosure; motion with purpose.
- **Observability/analytics:** structured logs, health, metrics, traces where useful, audit trails; privacy-respecting product analytics.
- **Legal/IP:** licensing, attribution, terms, privacy, content rights, marketplace/manufacturing liability.
- **Data/migration:** additive migrations, backward compatibility, rollback plans, export/import, no destructive changes without a plan.
- **Community safety:** moderation, reporting, trust/safety, abuse prevention.

---

## Explicitly not in this roadmap now

The following are planned stages or later ambitions, **not current work**:

- Full EDA and firmware development environments, automated electrical verification and vendor integrations.
- General mesh Booleans, multi-axis part rotation, PCB Studio, AI Design Assistant.
- Marketplace, payments, pricing, payouts.
- Manufacturing integrations, printer management, CNC control, production systems.
- Large refactors or design-system replacement.

---

## Sequencing principles

1. **Prove the vertical slice first.** Creation → publication → discovery → use must work for a simple 3D model before adding PCB/firmware/community/marketplace complexity.
2. **Respect dependencies.** Auth before writes; storage before real previews; project/version model before multi-asset publishing; community before a marketplace; ecosystem before manufacturing.
3. **No premature services.** A modular monolith with clear boundaries beats microservices invented for a four-model catalog.
4. **Research can overlap; implementation should not skip exit criteria.** It is fine to investigate PCB Studio or AI early, but do not build a speculative platform.
5. **Docs and code must agree.** Every stage entry should record what is implemented, what is planned and what was verified.
6. **Security/accessibility/i18n are not Phase 8.** They shape the data model and UI from the beginning where they are cheap, and are tested before public exposure.
7. **Directional, not promissory.** The roadmap is a decision aid, not a guarantee of dates, scope or partnerships.
