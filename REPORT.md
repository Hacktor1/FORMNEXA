# Verification report — FORMNEXA (PHASE 0 final cleanup + PHASE 1 + PHASE 1.2 + PHASE 1.2.1 + PHASE 1.3 localization + PHASE 1.3.1 brand/ecosystem pass + docs-only vision/architecture pass)

**Date:** 2026-12-08 (the PHASE 1.2 work itself is dated 2026-12-07)
**Scope:** FORMNEXA PHASE 0 final cleanup, the first PHASE 1 delivery (design system, unified navigation, homepage, Explore discovery, model cards, production database-password guard and environment/docs consistency), the PHASE 1.2 model detail / 3D preview / pagination delivery, the PHASE 1.2.1 audit hardening (public API visibility filtering, model detail 404-vs-error flow, 3D listener lifecycle, search metadata correction and regression tests), the **PHASE 1.3 localization delivery** (English default + Czech `/cs`, locale routing, shared catalogs, localized metadata/canonical/hreflang, Czech pluralization, language switcher and a localized 404), the **PHASE 1.3.1 brand/ecosystem cleanup** (incorrect brand spelling, homepage/footer/meta positioning and regression tests), the **PHASE 1.4.3 authentication completion** (Argon2 pinned in the project and lockfiles, email-verification enforcement, independent multi-device sessions with idle/absolute expiry, CSRF and revocation tests, production email configuration, CI lockfile/Postgres/Docker checks and this report), and a **documentation-only** pass that expands FORMNEXA from a 3D model library into a global DIY ecosystem. PHASE 0 is closed; PHASE 1, PHASE 1.2, PHASE 1.2.1, PHASE 1.3, PHASE 1.4 and PHASE 1.4.3 are implemented and verified locally. PHASE 1.3.1 is a copy/test/docs pass with no product capability. The authentication foundation is implemented, tested and CI-tracked, not merely a local note. **PHASE 1.5.1** now implements a minimal creator identity (one profile per account, unique slug/website/public DTO, owner-only edit) and project ownership (`projects` with draft/published status, private/unlisted/public visibility, private defaults, owner-scoped writes, public published public/unlisted reads), verified locally and in CI. Roles, collaborators, uploads and full Creator Studio remain planned. See the PHASE 1.4.3 and PHASE 1.5.1 sections and "Not verified".
**Status:** PHASE 0 verified by commit `5ed4288` (run 47881621814) and the earlier CI fix commit `ef178f2` (run 47867928706). PHASE 1 first delivery implemented in commit `e650955`; PHASE 1.2 implemented in commit `7a1fe9d` (model detail, 3D preview slot, pagination, 404 handling). PHASE 1.2.1 is implemented and verified: code commit `e59b166`, GitHub Actions run 47948769282 (all three jobs passed). **PHASE 1.3 is implemented and verified on GitHub:** implementation commits `b80b8b2` and `673f0a7` are on `main` at `db08892`, with a docs-only follow-up commit recording this report; the first CI run for this delivery (48036466039) failed only because its stale homepage assertion still expected the old Czech default, and the corrected check in `db08892` produced a green run 48037026830 with all three jobs passed. **PHASE 1.3.1** is implemented as a brand/copy/test/docs pass: it adds regression coverage for the canonical brand spelling and the broader DIY positioning, and it updates the roadmap/architecture/database/README/report. It changes no authentication, database or product capability; its verification is recorded below. PHASE 1.4.3 completes the authentication blockers: Argon2 is pinned in the project and lockfiles, login enforces e-mail verification, sessions are independent with idle/absolute expiry, password change revokes all sessions and issues a fresh current session, and the workflow now runs lockfile, SQLite, PostgreSQL 17, frontend, build and Docker checks. **PHASE 1.5.1** is implemented and verified: implementation commit `b17e035` (the final commit, including the migration-downgrade fix) produced green CI run `48335866795` with all four jobs passed. The implementation is committed and CI-tracked; the exact commit and final run are recorded in Part D and the PHASE 1.5.1 section. The local Docker daemon/compose-up and production deployment are not available/performed in this environment. See the PHASE 1 section and "Not verified".

## Documentation pass — expanded FORMNEXA vision, roadmap, architecture and database model (2026-12-08)

**Status:** documentation-only. This pass updates `docs/VISION.md`, `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `README.md` and this report. **It does not implement any product feature.** No application code, API route, schema, migration, UI, service, dependency or test was changed by this pass. The implementation remains the verified PHASE 1.2.1 foundation: code commit `e59b166`, HEAD before this documentation pass `efcbd3bd`.

**Commit:** the documentation expansion is commit `02a67c903e1d9753fa4d46852ed7384756b1a061` (`02a67c9`), pushed to `main` above `efcbd3bd`. This record update is a follow-up docs-only commit on top of it; it does not change the implementation. The baseline this pass documents is `efcbd3bd` / code `e59b166` / CI run 47948769282.

**What changed**

- `docs/VISION.md` — rewritten around the global DIY ecosystem and the **One Project. Everything Connected.** concept: a project can contain 3D models/CAD, PCB/electronics, firmware/source, components, datasheets, documentation, build guides, media and (later) production specifications. It separates the current read-only 3D library from creator publishing, Creator Studio, PCB/firmware, AI, marketplace and manufacturing. It also records the current project-based asset model as a design direction and the global English-default/Czech-additional language requirement.
- `docs/ROADMAP.md` — expanded into six stages: (1) Foundation & Model Library, (2) Creator Studio & Community, (3) DIY Ecosystem — PCB, electronics, components, firmware, documentation, (4) FORMNEXA Studio & AI, (5) Marketplace, (6) Manufacturing Network. Each stage has goals, concrete capabilities, exit criteria, dependencies/risks and a status. Stage 1 is marked partly implemented; Stages 2–6 are 🟧/⬜ planned or long-term. The file explicitly says this is directional, not a delivery schedule, and that no dates/partnerships are promised.
- `docs/ARCHITECTURE.md` — rewritten to separate **current implementation facts** from **target architecture (proposed, not implemented)**. It documents the actual FastAPI/Next.js/SQLAlchemy/Alembic stack, the seven current tables, the current API surface (`/healthz`, `GET /api/models`, `GET /api/models/{slug}`), the request/pagination flow, the 3D preview slot, the test/CI status and current limits (no auth/uploads/versions/components/guides/discussions/production specs; empty `model_files`; `preview3d.url` null; Czech-only UI). The target section proposes a modular monolith with project-centric modules, the Project/ProjectAsset/ProjectVersion/AssetType/AssetFile/Component/ProjectComponent/BuildGuide/BuildStep/Discussion/ProductionSpecification/Lineage concepts, relationships and worked examples (minimal project, smart lock, enclosure/PCB linkage, datasheet→component→BOM, guide→version), asset-type extensibility, publishing/version rules, API boundaries, frontend/i18n, storage/search/worker, security/privacy/rights, deployment/migration policy and current-vs-target mapping. It explicitly rejects premature microservices, a big-bang rewrite and any claim that the current schema is already the target.
- `docs/DATABASE.md` — documents the current schema table-by-table (columns, types, constraints, indexes, seed counts, migration `0001_init`, API/DB notes, verification counts) and then a **proposed** target model, clearly marked not implemented: `creators`, `projects`, `project_versions`, `project_assets`, `asset_types`, `asset_files`, `components`, `project_components`, `build_guides`, `build_steps`, `discussions`, extended `licenses`, `production_specifications`, `project_lineage`, `tags`, target `collections`/bookmarks and localization/content-translation concepts. It includes relationships, worked examples, proposed constraints/indexes, migration policy, current verification and an explicit “not implemented” list. No migration or DDL is added.
- `README.md` — updated to reflect the implemented PHASE 1/PHASE 1.2.1 reality (detail page, pagination, 61 passed/1 skipped, 12 frontend tests, CI run) and to point to the new vision/roadmap/database docs; the scope note now says the expanded ecosystem is future work and this pass is docs-only.
- `REPORT.md` — this section, recording the doc-only change, the architectural decisions, unresolved questions/risks and the explicit “not implemented” boundary.

**New product vision (summary)**

FORMNEXA is a global ecosystem for people who build things, not another Printables/Thingiverse clone or a generic file host. The **Project** is the unit of the product, not an STL file. A project can be minimal (one 3D model) or complete (3D enclosure + PCB + firmware + BOM + datasheets + guide + media + later production specification), and optional sections must never force a simple project to carry advanced complexity. The product loop is Create → Publish → Explore/Community/Learn → Remix/improve → (optional, long-term) Manufacturing. Explore is the discovery center rather than a maze of technical top-level categories; Community and Learn are destinations; Create is a unified entry point with progressive disclosure; My Workspace is the private creator surface. AI, built-in 3D/PCB studios, a marketplace and a manufacturing network are independent future modules, not dependencies of the core catalog.

**Proposed project architecture (summary)**

The target is a **modular monolith**, not a microservice mesh. The proposed domain model:

- `creators` — public identity (person/organization), optional future account link.
- `projects` — the aggregate/root; title/slug/status/visibility/creator/category/default license, with optional difficulty/time/language.
- `project_versions` — released snapshots with changelog/release date/parent, so a build guide, firmware or production file can be tied to an exact revision.
- `project_assets` — typed assets (`3d_model`, `cad`, `pcb`, `schematic`, `firmware`, `source_code`, `document`, `datasheet`, `bom`, `build_guide`, `image`, `video`, …) via an `asset_types` registry; each has optional role/order/metadata and an optional license override.
- `asset_files` — binary metadata (purpose, MIME, size, SHA-256, internal storage key, scan status) with multiple files per asset and no public storage paths.
- `components` + `project_components` — catalog part (manufacturer/part number/datasheet/lifecycle/specs) and the project’s chosen part with role, quantity, unit, notes/substitutes; this is the structured BOM link, separate from the catalog entry.
- `build_guides` + `build_steps` — versioned, ordered instructions linked to a project/version.
- `discussions` — threaded comments/Q&A/feedback on a project/version, with moderation status.
- `licenses` (extended) — code, share-alike/compatibility metadata, attribution, commercial/modification terms; per-project default and per-asset override with a precedence rule.
- `production_specifications` — optional process/material/quantities/tolerances/file requirements/compliance/partner constraints, deliberately separate from the core library.
- `project_lineage` — explicit remix/derivative parent-child relationships with license compatibility/attribution.
- `tags` and target `collections`/bookmarks — normalized discovery facets and owned, visible collections.

Relationships and examples are in the architecture/database docs: a minimal project is valid with one 3D asset; a smart lock can link PCB → firmware/revision → BOM/components/datasheets → enclosure → guide/version; a PCB revision change creates a new version or an explicit compatibility record; a guide belongs to a version, not a permanent global page. A released version is treated as an immutable manifest; edits create a new version/draft. Type-specific data uses explicit core fields plus validated JSON where genuinely format-specific, not a generic EAV table for everything.

**Roadmap (summary)**

| Stage | Outcome | Status |
|---|---|---|
| 1. Foundation & Model Library | Trustworthy catalog, then accounts/publishing/real 3D serving/i18n | Foundation and first library slice implemented; accounts/publishing/i18n planned |
| 2. Creator Studio & Community | Create/version/publish complete projects; follow/comment/collect/remix | 🟧 planned |
| 3. DIY Ecosystem — PCB, electronics, components, firmware, documentation | Projects represent and connect the full technical stack; BOM/version compatibility | ⬜ long-term/later |
| 4. FORMNEXA Studio & AI | Browser 3D Studio (later PCB Studio), AI assistant across asset types | ⬜ long-term/later |
| 5. Marketplace | Sell digital work with rights, pricing, payouts, disputes | ⬜ long-term/later |
| 6. Manufacturing Network | Optional production via partners, quotes/fulfillment, separate from the core library | ⬜ long-term/later |

The ordering principle is a proven vertical slice: accounts/publishing before multi-asset Creator Studio; project/version model before community/remix; ecosystem/studio/AI before marketplace; marketplace/licensing before manufacturing. Research may overlap, but implementation should not skip exit criteria.

**Architectural decisions recorded**

1. **Project-first, asset-centric.** A project is the aggregate/root; assets, versions, components, guides and discussions hang off it. A file is not the product.
2. **Optional capabilities.** A simple 3D project must remain valid with no PCB/firmware/BOM/guide. Advanced sections are revealed progressively.
3. **Explicit, version-aware relationships.** Firmware points to a hardware/PCB revision; BOM/components to a revision; guides/production specs to a project version. Relationships are data, not free-text notes.
4. **Asset-type registry, not a project per domain.** Adding PCB/firmware/manufacturing should plug into `ProjectAsset`/`ProductionSpecification`; no separate top-level “projects” with different semantics.
5. **Modular monolith.** One deployable API/web plus a worker only when processing is real; clear domain boundaries. No microservices/event sourcing/distributed transactions for a four-model catalog.
6. **Additive evolution, no big-bang rewrite.** Future schema work uses additive migrations, dual-read/dual-write or feature flags where needed, keeps the current API working, and retires old entities only after contracts are stable. The current data is seed/demo only (4 models, empty file/collection tables), but the migration plan for real user data is an open question.
7. **API/file safety.** Public responses must not expose `storage_path`/checksums; files use controlled serving/signed URLs; uploads validate MIME/content, size/quotas and scanning; auth/authorization exist before writes.
8. **Global by design.** English default UI, Czech additional, locale routing/catalogs, `Intl` formatting, UI language separate from content language, future RTL/currency/tax planning. This pass does not implement i18n; it makes the target explicit.
9. **Progressive disclosure.** A beginner sees a simple welcoming product; advanced asset types/versions/components/production options appear when relevant. Animations must respect performance/accessibility; no fake data.
10. **Manufacturing separate.** Production specifications/partners are optional and outside the core library; no printer/CNC/manufacturing integration now.

**Unresolved questions and risks**

- Exact version-manifest/asset-versioning model (join table vs nullable links vs asset versions) and how draft/published states interact.
- Account/creator identity and organization/collaboration roles; whether accounts and public creators are separate from day one.
- Which 3D formats and EDA/firmware integrations first; how to validate them safely; full EDA/PCB Studio is a much later, larger investment.
- Content translation workflow, terminology and whether public metadata is multi-language.
- Licensing/remix/marketplace rules, especially commercial use, resale, share-alike and attribution; legal review.
- AI scope/providers/costs/provenance/evaluation and human-in-the-loop rules; AI outputs must not be presented as verified engineering/legal advice.
- Manufacturing partner/liability/quality/economics model; production spec validation.
- Migration strategy for any real user data, if accounts/uploads exist before a clean break; current data is only seed/demo data.
- Moderation/trust/safety, abuse/spam and community-contribution flows.
- Search strategy: keep database search or introduce Meilisearch when justified (config exists but is not wired); index must be rebuildable.
- Whether collections are personal, creator-curated or both; remix-chain display and analytics/privacy boundaries.
- No production deployment, load testing, backup/restore drills or monitoring were performed; the local Docker daemon is not usable, so image checks use Podman.

**Verification for this documentation pass**

- **No code/tests were changed.** Existing verified state remains: backend **61 passed, 1 skipped** (62 collected) on SQLite; the PostgreSQL migration test passes separately against PostgreSQL 17; frontend **12 passed** in 4 files; lint/typecheck/build 0. The last code commit `e59b166` was verified by GitHub Actions run 47948769282 (all three jobs passed). The baseline docs-only commit `efcbd3bd` is the parent of this documentation pass.
- `git diff --check` was clean and the full diff was reviewed before commit. No secrets, `.env`, database files, `node_modules`, `.next` or `.venv` are staged.
- CI run `48002833552` for `02a67c9` passed all three jobs (Backend, Docker, Frontend): https://github.com/Hacktor1/FORMNEXA/actions/runs/48002833552 . This record commit is docs-only and adds no functional change; it will be covered by the next CI run. No feature behavior is claimed by this pass.
- Local Docker daemon/compose-up and production deployment remain unavailable/not performed; image checks previously used Podman + PostgreSQL 17.

**Deliberately NOT implemented by this pass**

- Content ownership, authorization, profiles, uploads, publishing, Creator Studio, file serving, real 3D files or a working 3D viewer.
- Project versions, components/BOM, build guides/steps, discussions, production specifications or remix/lineage.
- 3D Studio, PCB Studio, AI Design Assistant, marketplace/payments, manufacturing integrations or printer/CNC control.
- Database migrations/schema changes, large refactors or design-system replacement.
- Any claim that the current `models`/`model_files`/`collections`/`licenses` schema is already the target project/asset model.

---

## Result

| Area | Check | Result |
| --- | --- | --- |
| Backend tests | `cd apps/api && uv run pytest -q` | **61 passed, 1 skipped** (62 collected; PHASE 1.2 added 4 model tests, PHASE 1.2.1 added 4 visibility tests) |
| Env example placeholders | Production config tests reading `.env.example` | `change...only`/`change...ring` rejected; valid unique values accepted |
| Frontend runtime API URL | Clean build with `API_BASE_URL=18081`, `next start` with `18082` | served `mock-b` (not `mock-a`); no client-chunk leaks |
| Frontend error state | `next start` with closed API port `19999` | error state preserved; no internal URL in HTML |
| PostgreSQL migration test (17) | `TEST_DATABASE_URL=... uv run pytest -q -m postgres` (Podman `postgres:17-alpine`) | **1 passed** |
| Docker build/run (17) | image build + container on PostgreSQL 17 | migrations complete, `/healthz` 200, `/api/models` 4, `appuser` |
| Frontend install | `npm ci` in `apps/web` | OK |
| Frontend lint | `npm run lint` | **0** errors/warnings |
| Frontend typecheck | `npm run typecheck` (`tsc --noEmit`, strict) | **0** |
| Frontend build | `npm run build` (Next 16.4.6) | **0** |
| Public API visibility | `GET /api/models` vs. a private row; `GET /api/models/{slug}` | 4 public only; private direct 404; `total`/pagination public-only (API tests + HTTP smoke) |
| Model detail flow | `page.test.tsx` + production Next with API up/down | 404 → notFound; 500/network → ErrorState 200; success → detail |
| 3D preview lifecycle | `attachViewerEvents` helper + block `url=null` | listeners attached/removed; no viewer without URL; no fake GLB |
| HTTP smoke | dev SQLite + production Next on 3100 | public 200, private/missing 404, API-down ErrorState 200 |
| Homepage HTTP | `GET /` | 200; header, native GET form, 6 categories, CSS link; no "Tisíce", no "Kolekce", no Google Fonts, no `onSubmit` |
| Explore/search | `/explore?q=rack`, `?category=robotics`, `?q=neexistuje`, `?category=tools` | 1 result / 1 result / empty state / 0 |
| API down/up | page with API stopped, then restarted | "API není dostupné / Zkontrolujte, že běží FastAPI" → data again |
| CORS | allowed and denied origins | 2 allowed (`localhost:3000`, `127.0.0.1:3000`); `evil.example` gets no `access-control-allow-origin` |
| Docker build | `podman build -f infrastructure/docker/Dockerfile.api .` | OK (~233 MB) |
| Docker run/health/data | Podman + PostgreSQL 17, `RUN_MIGRATIONS=true` | `/healthz` 200; `/api/models` 4 models; runs as `appuser` (`uid=1000`); restart idempotent |
| Docker negative tests | missing/short/placeholder `SECRET_KEY`, default DB password, CORS `*` | all exit 1 with a clear error |
| Compose config | `docker compose config` | errors when `SECRET_KEY`/`POSTGRES_PASSWORD` are missing; correct `DATABASE_URL`/`RUN_MIGRATIONS` with values |
| Lockfile | clean venv from `requirements.lock.txt` | 18 packages; backend tests pass |
| CI workflow | YAML parse; 3 jobs, 7/5/3 steps; final GitHub Actions run 47881621814 (`5ed4288`); earlier run 47867928706 (`ef178f2`) | valid syntax; all three jobs passed in both runs |
| CI backend install | `cd apps/api && pip install -r ../../requirements.lock.txt` | 18 direct lockfile requirements satisfied; no errors |
| CI workflow contract | `yaml.safe_load` + parsed job comparison vs `HEAD` | 3 jobs; frontend/docker unchanged; cache path repo-relative; install path fixed |

## CI fix verification (2026-12-07)

*This section records the earlier CI fix (`ef178f2`, run 47867928706). The final hardening commit `5ed4288` was verified by run 47881621814 (see "Final CI verification" above).*

### Change

- `.github/workflows/ci.yml`: the backend install now uses the repository-root lockfile from the `apps/api` working directory: `pip install -r ../../requirements.lock.txt`.
- `cache-dependency-path` remains `requirements.lock.txt`. `actions/setup-python` resolves cache paths relative to the repository root, not to `defaults.run.working-directory`; changing it to `../../...` would point outside the repo. Verified against the setup-python caching ADR. No workflow structure or PostgreSQL service changes.
- `docs/SECURITY.md`, `docs/ARCHITECTURE.md` and `README.md` now say single-stage / no build stage. `infrastructure/docker/Dockerfile.api` was not changed: it is a single `FROM python:3.11-slim-bookworm` stage with runtime dependencies installed from the lockfile, the app copied, `appuser` created and the entrypoint set.

### Commands and results

| Command / check | Result |
| --- | --- |
| `cd apps/api && .venv/bin/python -m pip install --upgrade pip && .venv/bin/python -m pip install -r ../../requirements.lock.txt` | pip 26.3 installed; all 18 direct lockfile requirements already satisfied; no errors |
| `cd apps/api && .venv/bin/python -m pytest -q` | **25 passed, 1 skipped** (26 collected; the skip is the PostgreSQL marker) |
| Podman `postgres:17-alpine` on `127.0.0.1:55433`; `TEST_DATABASE_URL='postgresql+psycopg://formnexa:***@127.0.0.1:55433/formnexa' .venv/bin/python -m pytest -q -m postgres` | **1 passed** |
| `yaml.safe_load` on `.github/workflows/ci.yml` | 3 jobs: backend, frontend, docker |
| Parsed job comparison against `HEAD:.github/workflows/ci.yml` | `frontend unchanged: True`; `docker unchanged: True` |
| `git diff --check` | clean |
| Case-insensitive search for `multi[- ]stage` | 0 remaining claims after the README/SECURITY/ARCHITECTURE updates |
| GitHub Actions run 47867928706 (commit ef178f2) | **success** — backend, frontend and Docker jobs all passed; <https://github.com/Hacktor1/FORMNEXA/actions/runs/47867928706> |

### CI result and remaining notes

- **GitHub Actions:** run 47867928706 (commit ef178f2) passed: backend, frontend and Docker jobs all succeeded. This report update is docs-only and does not change the workflow.
- **Frontend/Docker CI jobs:** executed and passed in run 47867928706; the workflow job definitions were also compared as unchanged against HEAD.
- **PostgreSQL service:** the GitHub backend job ran its `postgres:17-alpine` service and the migration test passed in run 47867928706; the local Podman `postgres:17-alpine` run is a separate local check.

## Final hardening (second pass, 2026-12-07)

This pass closes the three remaining PHASE 0 findings. The detailed per-finding report is in `docs/AUDIT_FIX_REPORT.md` section 2.10.

| Finding | Fix | Actual verification |
| --- | --- | --- |
| Production config accepted `change...only` / `change...ring` from `.env.example` | `config.py` registers `_ENV_PLACEHOLDERS` in both `_PLACEHOLDER_SECRETS` and `_DEFAULT_DB_PASSWORDS`; new tests read the template, assert registration, reject both placeholders and accept unique values. | `pytest -q` → **53 passed, 1 skipped** (54); targeted `-k "env_example or accepts_unique"` → **4 passed**; PostgreSQL 17 migration → **1 passed**. |
| Frontend embedded `NEXT_PUBLIC_API_URL` at build time | `/explore` reads `API_BASE_URL` per request in the server component and passes it to `fetchModels`; no `NEXT_PUBLIC_*`; error copy no longer prints the URL. | Clean build with `18081`, `next start` with `18082`: `/explore?q=runtime` served `mock-b`, not `mock-a`; client chunks had no `18081`/`18082`/`127.0.0.1:1808`; closed port `19999` kept the error state with no URL in HTML. |
| README claimed author search; API searches slug/title/description | Corrected the README and the `/explore` copy to the actual implementation; no search feature was added (accurate documentation preferred over scope creep). | API search tests pass; real `/explore?q=rack` → 1 result (`Modular Electronics Rack`), empty query → empty state, `/explore` → full list. |

Also checked: Dockerfile entrypoint path (`/usr/local/bin/formnexa-entrypoint`), `.env.example` placeholder comments, `.gitignore`/tracked files (no `.env`, `node_modules`, `.next`, DB files), and the frontend/backend variable names (`API_BASE_URL` vs `DATABASE_URL`/`SECRET_KEY`/`CORS_ORIGINS`). Docker image build/run on PostgreSQL 17: migrations complete, `/healthz` 200, `/api/models` 4, runs as `uid=1000(appuser)`.

### Final CI verification

The final hardening commit `5ed4288` was pushed to `main`; GitHub Actions run 47881621814 (<https://github.com/Hacktor1/FORMNEXA/actions/runs/47881621814>) passed all three jobs: Frontend 22s, Backend 29s, Docker 47s. The earlier CI fix commit `ef178f2` was verified by run 47867928706 (<https://github.com/Hacktor1/FORMNEXA/actions/runs/47867928706>), which also passed all three jobs. The workflow itself was not changed in the final hardening commit.

## PHASE 1 — MODEL LIBRARY (first delivery, 2026-12-07)

**Status:** PHASE 0 is closed (commit `5ed4288`, run 47881621814). The first PHASE 1 delivery is implemented and verified: the design system, unified navigation, the redesigned homepage, the Explore discovery page, reusable model cards, the production database-password guard and the environment/docs consistency. The model detail page/3D preview slot and pagination were added in the **PHASE 1.2** section below; import/upload and the additional filters/sorting remain.

### Design system

- A dark technical theme with ink/blue tokens in `apps/web/app/globals.css`: `bg #080a0d`, `surface #0f1318`, `surface-2 #151b22`, `elevated #1c242d`, borders `#26303a`/`#3a4855`, foreground `#f2f5f8`, muted `#9ba8b5`, faint `#71808f`, accent `#6fb3ff`, accent-strong `#93c5ff`, success/warning/danger. System font stacks only (no external fonts); a type scale from `text-display` (clamp 2.75–4.75rem, 650) through `text-h1/h2/h3`, the mono `text-eyebrow`/`text-meta`, `text-lead`, `text-body` and `text-small`; radii 8/12/16/20px; subtle shadows; 1px borders; a 4px spacing rhythm; `.panel`/`.panel-soft`/`.bg-grid`; focus-visible 2px accent; reduced-motion support. The full rules, component map and implementation map are in `docs/DESIGN_SYSTEM.md`.
- Components: `Button`/`ButtonLink`, `Badge`, `Icon`, `SearchBar`, `CategoryPill`, `CategoryCard`, `ModelCard`, `SiteHeader`, `SiteFooter`, `EmptyState`, `ErrorState` and the Explore loading route. `ModelCard` shows the real preview/placeholder, title, category, author/license when available and the slug; it is prepared for a future 3D preview slot.

### Homepage

- The hero explains the product, has a prominent search that goes to `/explore?q=...`, shows the real category grid and the real featured models (the seed API has 4 models), with a clear path to Explore. The hero/featured counts are 4/3 from the real API response; no fake statistics. The empty/error states are handled when the API has no data or is unavailable.

### Explore

- `/explore` reads `q`/`category` from the URL, calls the real API (`/api/models?q=&category=`), shows the real result count (`Zobrazeno N model…` with Czech pluralization), the responsive `ModelCard` grid, the loading route, the empty state and the API error state with a retry/explore action. The text search and category filter actually change the API results; the URL is shareable. The existing `/api/models` contract is preserved.

### Model cards and previews

- `ModelCard` is reusable: preview image/placeholder, title, category, author (when available), license (when available) and slug/metadata. The preview component is separated so a future 3D viewer can replace the image/placeholder without changing the card's data/layout contract. No 3D viewer is implemented in this delivery, per the task boundary.

### Backend / PHASE 0 final fixes

- Production `DATABASE_URL` passwords now require at least 16 characters; the placeholder list in `config.py` matches the forbidden values; the new tests cover a realistic long password, a 15-character negative, the placeholder/default values and the positive/negative cases, while safe development/test values still work. The `.env.example` documents `API_BASE_URL` with a safe local default (`http://127.0.0.1:8000`) for local development; the Docker architecture uses the service URL `http://api:8000` inside the network. `docs/SECURITY.md`, `docs/ARCHITECTURE.md` and `README.md` now describe the actual `APP_ENV` values (including `staging`) and the actual placeholder/security behavior.
- The final backend suite: **57 passed, 1 skipped** (58 collected) on SQLite; the PostgreSQL 17 migration test: **1 passed** with a fresh Podman `postgres:17-alpine` database. The skip is the PostgreSQL marker in the SQLite run; the explicit Postgres run passes it. (The earlier first-delivery count was 53 passed/1 skipped; the PHASE 1.2 model tests added 4.)

### Verification

- Frontend: `npm run lint` 0 errors/warnings; `npm run typecheck` (strict) 0; `npm run build` 0. Clean build with `API_BASE_URL=http://build-invalid:9999`, then `next start` with `http://127.0.0.1:8000`: the homepage served the 4 real seed models (`starter-robot-arm`, `desktop-calculator`, `smart-lock`, `modular-rack`), `/explore?q=rack` served `modular-rack` with "Zobrazeno 1 model", and the build URL was absent from the client JS and the HTML (0 matches). The invalid runtime URL (`http://127.0.0.1:9999`) preserved the error states (Explore "Zkusit znovu"; homepage "Zatím"/error copy) without crashing. The homepage count text was corrected during the runtime verification: it now reads "Zobrazeno 4 modely" / "Zobrazeno 3 modely" (no duplicated plural).
- Docker/Podman: the API image built with `podman build -t formnexa-api:audit -f infrastructure/docker/Dockerfile.api .`; the container ran against the fresh PostgreSQL 17 container with `RUN_MIGRATIONS=true`; `/healthz` returned 200 (`status: ok`, `database: reachable`), `/api/models` returned 4 models with the expected slugs. The Docker image runs as `appuser` (the existing image behavior).
- GitHub Actions: the final PHASE 1 implementation commit is `e650955`; the final docs commit that records this report is the verification run; the three jobs (backend, frontend, Docker) must pass. The final report includes the run link/hash. The earlier PHASE 0 runs 47867928706 and 47881621814 passed all three jobs.
- The final PHASE 1 implementation commit is `e650955`; the final docs commit that records this report is the CI verification run. The final report includes the run link/hash.

### What is left / next step

- The next recommended step is the model detail page with the 3D preview (the card/preview architecture is ready; the viewer itself is a later PHASE 1 task), followed by import/upload, pagination/total and the additional filters/sorting. After the Model Library is complete, the next roadmap phase is Creator Studio; then AI Design Assistant, Manufacturing and the Manufacturing Network.
- Residual PHASE 0 risks remain (public read catalogue, no auth/rate limiting/uploads; pagination/total is implemented for the list endpoint; the entrypoint runs migrations in each replica; the production deployment is not performed). They are documented in `docs/SECURITY.md`/`docs/AUDIT_FIX_REPORT.md`.

## PHASE 1.2 — MODEL DETAIL, 3D PREVIEW AND PAGINATION (2026-12-07, code commit `7a1fe9d`)

**Status:** implemented and verified locally. Accounts, uploads and creator publishing are still planned (see `docs/ROADMAP.md`); this phase does not implement them. The code commit is `7a1fe9d`; its GitHub Actions run is recorded at the end of this section.

### API detail and list pagination

- `GET /api/models/{slug}` returns one public model with metadata, a `files`
  array (`filename`, `format`, `size`, `created_at`) and `preview3d`
  (`supported_formats`, `format`, `url`). `storage_path` and `checksum` are
  internal and are not serialized, so no server path leaks. Unknown slug →
  404; missing optional metadata is omitted/empty rather than invented.
- `GET /api/models` now returns `total` (number of matches) and `count` (rows in
  the page), with `limit` 1–500 (default 100), `offset` ≥ 0 and deterministic
  ordering by model id. Invalid `limit`/`offset` → 422. The frontend always sends
  `limit=12`; the API default is larger for clients that do not paginate.
- Tests cover the default/max limits, the 500/501 boundaries, negative offsets,
  total across pages and stable ordering; the full backend suite is **57 passed,
  1 skipped** (58 collected).

### Model detail UI

- `/models/[slug]`: server component with title, description, category, author,
  license and terms, available files/formats, thumbnail, metadata and a back
  link. `loading.tsx` gives a skeleton; `not-found.tsx` reuses the shared 404 UI;
  API failures render an `ErrorState` with a retry link.
- `middleware.ts` pre-checks `/models/:slug` and rewrites a missing model to
  `/404` with HTTP 404 (the route-segment not-found otherwise renders with 200).
  If the API is unreachable, the middleware passes through and the page shows its
  error state rather than hiding a real 500.
- `app/404/page.tsx` and `components/not-found/model-not-found.tsx` share the
  Czech 404 copy; the browser/runtime check confirmed a real 404 status and the
  "Neexistuje" heading.

### 3D preview slot

- `@google/model-viewer` for GLB/GLTF in a lazy `next/dynamic` client component
  (`ssr:false`), orbit `0deg 75deg 105%`, auto-rotate, poster from the thumbnail,
  loading/error/retry. No upload and no fake assets: the seed has no 3D files and
  there is no public file-serving route, so `preview3d.url` is `null` and the UI
  shows a placeholder. The `Model3DPreview` data interface is ready for real
  files; this is the intentionally deferred upload stage.

### Pagination

- API: `total`/`count`/`limit`/`offset`, `limit` 1–500 (default 100), `offset` ≥ 0,
  deterministic id order; 422 on invalid parameters.
- `/explore`: `page` (default 1), 12 per page, `offset`, pages from `total`, an
  out-of-range page ("Strana neexistuje") with a link to the last page, and
  `q`/`category` preserved in every pagination link. Empty/error states and the
  loading route remain.
- Homepage: still `limit=12` for the hero/featured preview (it is a landing
  preview, not the paginated catalogue); Explore is the paginated listing.
- Frontend tests cover the URL builder (page omitted for page 1, filter
  preservation, category encoding); lint/typecheck/build pass.

### Verification (local)

- Backend: **57 passed, 1 skipped** (58 collected) on SQLite; PostgreSQL 17 fresh
  migration test **1 passed** (the Postgres marker is skipped in the SQLite run).
- Frontend: **vitest 5 passed**; `npm run lint` 0 errors/warnings;
  `npm run typecheck` 0; `npm run build` 0.
- API runtime: `/api/models` 200 (4 models); `?limit=2&offset=2` →
  `count=2`, `total=4`, slugs `smart-lock`, `modular-rack`; detail 200 for
  `starter-robot-arm`; unknown slug 404; `limit=0` 422.
- Web runtime: `/`, `/explore`, `/explore?q=rack`, `/explore?page=2` (out-of-range
  page: "Strana neexistuje" with a link to the last page, because only 4 seed
  models exist), `/models/starter-robot-arm` (200), `/models/nope` (404 status +
  copy), `/404` (404). The pages contain only the real seed data; no fake counts
  or assets.
- Docker: not re-run in this step (the Dockerfile/deployment is unchanged from the
  PHASE 1 verification).

### CI

- Code commit: `7a1fe9d`.
- GitHub Actions run: **47941429470** (<https://github.com/Hacktor1/FORMNEXA/actions/runs/47941429470>) — all three jobs passed: Backend (Python), Frontend (Next.js), Docker (API image). The run was triggered by the docs commit `a6691df` on top of `7a1fe9d`, so it verifies the same code plus this report.

## PHASE 1.2.1 — AUDIT FIXES & PUBLIC API HARDENING (2026-12-08)

**Status:** implemented and verified. This is an audit hardening slice, not a new product phase: no accounts, uploads or creator features were added. Code commit: the implementation commit for this section (recorded in the follow-up docs commit). GitHub Actions run: recorded there after the first push.

### Changes

- **Public API visibility** (`apps/api/app/api/models.py`): `GET /api/models` now applies `Model.visibility == "public"` to the query, the count/`total`, the page items and pagination; `GET /api/models/{slug}` returns 404 for a non-public slug (same as unknown), so existence is not disclosed. The public endpoints no longer expose private metadata. No user accounts or ownership model were introduced.
- **Model detail flow** (`apps/web/app/models/[slug]/page.tsx`): the page returns the prepared `ErrorState` for any non-404 API/network failure before the `notFound()` check; only `!model && !hasError` calls `notFound()`. A successful model renders the detail. A small `BackLink` keeps navigation in the error state. `loading.tsx`/`not-found.tsx` are unchanged.
- **3D preview lifecycle** (`components/viewers/model-3d-preview.tsx`): extracted `attachViewerEvents` and registered it in `useLayoutEffect` (before paint) with the same handlers removed in the effect cleanup. The block still returns the no-URL placeholder and only mounts the preview when opened. No fake 3D asset or URL was added.
- **Search metadata** (`app/explore/page.tsx`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`): the UI, API docs and roadmap now consistently say `q` searches slug/title/description and `category` is a separate filter. No author/license search is claimed, and the API was not expanded.
- **Tests:** new `app/models/[slug]/page.test.tsx` (404 → `notFound()`, 500 → `ErrorState`, network error → `ErrorState`, success → detail, error state keeps the back link), `components/viewers/model-3d-block.test.tsx` (no viewer without `preview3d.url`), `components/viewers/model-3d-preview.test.tsx` (attach/cleanup helper, no stale handlers after cleanup) and 4 API tests in `tests/test_models.py` (public listed, private excluded, direct private 404, `total`/pagination public-only).
- **CI:** added `npm test` to the frontend job so the page and 3D tests run in GitHub Actions.
- **Docs:** `docs/ARCHITECTURE.md` API table/flow/3D notes (public-only, non-public 404, listener lifecycle, no real GLB) and `docs/ROADMAP.md` PHASE 1.2.1 entry.

### Verification (local, 2026-12-08)

- Backend: `pytest --tb=short` → **61 passed, 1 skipped** (62 collected; the skip is the PostgreSQL marker). Targeted `tests/test_models.py` → **16 passed**.
- PostgreSQL 17 migration: fresh `formnexa_test` DB on the running Podman `postgres:17-alpine` (`formnexa-pg-test`, port 55432), `TEST_DATABASE_URL=... pytest -q -m postgres` → **1 passed**.
- Frontend: **vitest 12 passed** (4 files: 5 page, 1 block, 1 preview lifecycle, 5 existing); `tsc --noEmit` 0; `eslint . --max-warnings 0` 0; `npm run build` 0 (`/models/[slug]` and `/explore` dynamic, `/` static).
- HTTP smoke (dev SQLite `formnexa-dev.db`, API on 8000, production Next on 3100):
  - `GET /api/models?limit=100` → `total=4`, 4 public slugs; the private smoke row (id 5) is absent.
  - `GET /api/models/private-smoke-model` → **404** `{"detail":"Model not found"}`.
  - `GET /api/models?q=private` → `total=0`; `?limit=2&offset=2` → `count=2`, `total=4`, slugs `smart-lock`, `modular-rack` (private excluded from pagination).
  - `GET /api/models/starter-robot-arm` → 200.
  - Next `/models/starter-robot-arm` → 200 + title + "3D náhled zatím není otevřený" (no URL → no viewer).
  - Next `/models/private-smoke-model` → **404** (middleware/API); `/models/definitely-missing` → 404.
  - Next with `API_BASE_URL` pointed at a closed port: `/models/starter-robot-arm` → **200** with "Nepodařilo se načíst model" + "Zkusit znovu" (not a false 404); `/models/private-smoke-model` also 200/`ErrorState` while the API is down (it cannot know it is private without the API).
- `git diff --check` clean; no secrets, `.env`, DB, `node_modules`, `.next` or `.venv` staged.

### Limitations / not verified

- No real GLB/GLTF file is present in the demo, and none was added (no fake asset). The 3D runtime is not exercised with a real model file; `Model3DPreview` is unit-tested for the listener helper and the block for the `url=null` gate, not with `@google/model-viewer` and a real GLB. The architecture doc records this as outstanding.
- Private visibility is enforced in the public API only; there are no user accounts/ownership yet, so there is no authenticated "owner can see private" path. The task scope explicitly deferred accounts/concepts.
- The page tests mock `fetchModel`/`notFound`; the HTTP smoke covers the real Next/API paths for public, private, missing, and API-down cases, but not every query/filter combination (the API tests cover the query matrix).
- The dev DB smoke row `private-smoke-model` was removed after the HTTP checks; the seed remains 4 public models.

### CI

- Code commit: `e59b166` (full hash `e59b16656f9b46fefcdefd8b66add68a7bda94f0`).
- GitHub Actions run: **47948769282** (<https://github.com/Hacktor1/FORMNEXA/actions/runs/47948769282>) — all three jobs passed: Backend (Python) 35s, Docker (API image) 43s, Frontend (Next.js) 29s. The frontend job's new `Test` step ran the 12 frontend tests, including the new model-detail and 3D lifecycle tests. A docs-only follow-up commit records this result; it is not a code-verification run.

## What was changed

- **Backend hardening:** production guard for `SECRET_KEY` (≥32 chars, not a placeholder), unique DB password, no wildcard CORS in production; CORS allow-list middleware; Alembic relative paths and `DATABASE_URL`; migration init with 5 authors (including `Proprietary`), 6 categories, 5 licenses, 4 models, unique `ix_categories_slug`, SQLite/PostgreSQL compatibility, `downgrade`; removed the nonexistent `uvicorn-standard` from the lockfile; entrypoint runs migrations before uvicorn; Dockerfile runs as `appuser` with `--workers 4`; compose requires secrets and uses PostgreSQL 17.
- **Tests:** 5 test files + `conftest.py` for health, database/seeds, API search/filter, security guards/CORS and migrations (SQLite from another cwd, downgrade/reupgrade, PostgreSQL marker); `pythonpath = ["."]` fixes `uv run pytest`.
- **Frontend:** server-rendered home with a native GET form; new dynamic `/explore` with `q`/`category`, results, empty and API-error states; corrected Czech text; removed fake counts and nonexistent "Collections" links; removed `next/font/google`; Tailwind 4 with `postcss.config.mjs`, imported `globals.css`, fixed invalid selector; flat ESLint config; TypeScript 6.0.3 + `typescript-eslint` 8.74.0 (TS 7.0 is not supported by the pinned ESLint stack).
- **CI:** `.github/workflows/ci.yml` with backend (SQLite + PostgreSQL migration), frontend (`npm ci`, lint, typecheck, build, homepage checks) and Docker (image build, PostgreSQL 17, health, 4 models) jobs. Dummy values only, no production secrets, `permissions: contents: read`.
- **CI fix:** backend install path corrected to `../../requirements.lock.txt`; `cache-dependency-path` verified as repo-relative `requirements.lock.txt` and left unchanged; no other workflow or PostgreSQL changes. GitHub Actions run 47867928706 passed for the fix commit.
- **Final hardening:** production placeholder sets include every `.env.example` value (`change...only`, `change...ring`); `/explore` reads runtime `API_BASE_URL` (no `NEXT_PUBLIC_*`, no URL in the client or the error HTML); README and UI search copy now match slug/title/description; docs and the Dockerfile entrypoint path were corrected; `.env.example` comments state that the placeholders are rejected.
- **Docs:** `README.md`, `REPORT.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, new `docs/SECURITY.md`, new `docs/AUDIT_FIX_REPORT.md` with per-finding original state, fix, files, test result and remaining issues.
- **Docs accuracy:** `README.md`, `docs/SECURITY.md` and `docs/ARCHITECTURE.md` now state the single-stage Dockerfile (no build stage); the Dockerfile was not changed.

## Environment

- Podman 6.2.1; Docker Compose 5.8.1; Docker daemon not usable (`permission denied` on `/var/run/docker.sock`).
- PostgreSQL 17-alpine for the image run; `pgserver` PostgreSQL 16.2 for the embedded migration test; SQLite for the default suite.
- Python 3.11.17 in `apps/api/.venv` (system Python 3.14.9 is not the app runtime); uv 0.13.13.
- Node 26.13.1 / npm 11.20.0 locally; CI uses Node 22.
- PostgreSQL migration test: 1 passed with a fresh empty Podman `postgres:17-alpine` database; an earlier run used a fresh `pgserver` 16.2 database.

## Not verified / blocked

- **GitHub Actions:** `5ed4288` run 47881621814 passed; `7a1fe9d` run 47941429470 passed; PHASE 1.2.1 code commit `e59b166` run 47948769282 passed all three jobs (Backend 35s, Frontend 29s, Docker 43s); the docs-only follow-up commit that records this report update is a separate run. The earlier code fix `ef178f2` was verified by run 47867928706. Nothing is blocked by CI.
- **Docker daemon / `docker compose up`:** the Docker daemon is not accessible locally, so the image was built/run with Podman and compose was validated with `docker compose config`, not `up`.
- **CI Docker job:** ran and passed on GitHub in the final run 47881621814 (and in the earlier run 47867928706); the local Docker daemon is still unavailable, so the local image checks use Podman + PostgreSQL 17.
- **Production deployment:** not performed. The configuration is ready for secret injection and a migration job.
- **Pagination/total:** `/api/models` returns `total` (all matches) and `count` (page size), with `limit` 1–500 and `offset`; `/explore` paginates with preserved filters. Further work is server-side sorting/filtering, import/upload and larger catalogues — not adding pagination itself.
- **Migrations on replicas:** the entrypoint runs `alembic upgrade head` in each API container. For multiple replicas, run migrations as a separate one-shot job with a lock.
- **No auth/rate limiting/upload:** PHASE 0 is a public read catalogue; these are documented residual risks in `docs/SECURITY.md`, not implemented features.
- **TypeScript 7.0.2 → 6.0.3:** a dev-tooling downgrade to satisfy `typescript-eslint` 8.74.0; it is not a runtime change.

## Known issues

No open failures in the verified paths. The residual limitations are the ones above and are documented in `docs/AUDIT_FIX_REPORT.md` and `docs/SECURITY.md`.

## What is left

- **PHASE 1 / 1.2 / 1.2.1:** design system, unified navigation, homepage, Explore, model cards, model detail/3D preview slot, pagination and the PHASE 1.2.1 audit hardening (public visibility filtering, 404-vs-error detail flow, 3D listener lifecycle, search metadata) are implemented; import/upload and the additional filters/sorting remain. See the PHASE 1, PHASE 1.2 and PHASE 1.2.1 sections above.
- **Remaining roadmap phases:** user accounts/authentication and community publishing (uploads, creator profiles, Creator Studio) are next; AI Design Assistant, Manufacturing and the Manufacturing Network are later.
- **Before production:** secrets in a secret manager, explicit CORS, separate migration job, reverse-proxy/WAF, rate limiting, authentication/authorization if writes/uploads are added, backups/observability and the production deployment. The residual PHASE 0 risks are documented in `docs/SECURITY.md`/`docs/AUDIT_FIX_REPORT.md`.

## Next step

Continue with **user accounts/authentication** and then **community publishing** (create/edit/publish models and projects, drafts, uploads, safe storage, authorization); the next implementation stage is recorded in `docs/ROADMAP.md`. The PHASE 0 technical base, the PHASE 1.2 model library slice and the PHASE 1.2.1 audit hardening remain the verified foundation: `7a1fe9d` (run 47941429470) and `e59b166` (run 47948769282). The docs-only follow-up commit records the final report.

## PHASE 1.3 — localization delivery (2026-12-08)

**Status:** implemented and pushed to GitHub `main` at `db08892`. No pull request was created because the user explicitly asked for a direct commit and push to `main`. The working tree is clean and `main...origin/main` has no divergence.

**What changed**

- Added `apps/web/lib/i18n/` with shared typed catalogs, locale headers, path helpers, metadata/canonical/hreflang generation and explicit Czech pluralization (`one` / `few` / `many`, including 2–4, 22–24, 32–34, 42–44 and 0 handling). UI copy is localized; model content is intentionally not translated.
- Replaced `middleware.ts` with the Next.js 16 `proxy.ts`. It publishes `x-formnexa-locale` so the layout, metadata and not-found UI know the locale, and returns a real 404 with the localized UI for confirmed missing model slugs. API/network failures still fall through to the page error state rather than becoming false 404s.
- Added `app/cs/` routes (`/cs`, `/cs/explore`, `/cs/models/[slug]`) and made `/`, `/explore` and `/models/[slug]` English defaults. `<html lang>` is emitted per request; pages use `pageMetadata` with canonical and `hreflang` alternates.
- Added the `LanguageSwitcher` and wired header/footer/page components to the catalogs. The switcher preserves the current path, query and page in both directions (including `q=robot&page=2`).
- Added a localized root `app/not-found.tsx` and made `app/404/page.tsx` locale-aware; missing model URLs now return 404 with the correct language-specific title and body.
- Czech pluralization was implemented with explicit CLDR logic because Node's `Intl.PluralRules("cs").select(21)` reported `"other"` in the runtime. Tests cover 1/2–4/5+, 21, 101 and 0.
- Updated `README.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md` and `docs/DESIGN_SYSTEM.md` to describe the URL-based en/`/cs` behavior, the proxy, the dictionaries, metadata/canonical/hreflang, the UI-vs-content limitation and the current test count.
- Fixed the stale CI homepage assertion: it previously required the old Czech text on `/`, which is now correct because `/` is English. It now asserts the English default and also checks `/cs` for the Czech title and localized `/cs/explore` form action.

**Verification (local, 2026-12-08)**

- Frontend: `npm test` → **35 passed / 10 files**; `eslint . --max-warnings 0` → 0; `tsc --noEmit` → 0; `next build` → success (routes `/`, `/cs`, `/explore`, `/cs/explore`, `/models/[slug]`, `/cs/models/[slug]`, `/404`).
- Backend: `pytest` → **61 passed, 1 skipped** (62 collected; the skip is the PostgreSQL marker, which passes separately against PostgreSQL 17).
- Production HTTP smoke on the built app (`API_BASE_URL=http://127.0.0.1:8000`):
  - `/`, `/cs`, `/explore`, `/cs/explore`, `/models/starter-robot-arm`, `/cs/models/starter-robot-arm` → **200**, with correct `lang`, titles and localized Czech/English labels.
  - `/models/missing` and `/cs/models/missing` → **404** with `Model not found` / `Model nenalezen` titles.
  - Model detail pages carry the correct canonical and `hreflang` alternates; the model page labels are localized (`Autor`/`Author`, `Licence`/`License`, etc.).
  - Canonical/hreflang currently resolve to `http://localhost:3000` because `NEXT_PUBLIC_SITE_URL`/`VERCEL_URL` are unset in the local smoke; this is documented and is not a runtime defect.
- GitHub Actions: run **48036466039** (commit `673f0a7`) failed only the production-homepage check because the assertion still expected the old Czech default. After changing the check in **commit `db08892`**, run **48037026830** passed all three jobs: Frontend (Next.js), Backend (Python) and Docker (API image). The Docker job builds the API image, runs it against PostgreSQL 17 and verifies health plus the four public models.
- `git diff --check` clean; no secrets, `.env`, DB, `node_modules`, `.next` or build artifacts committed.

**GitHub state**

- At the time of the PHASE 1.3 section, `main` and `origin/main` were clean; the implementation commits `b80b8b2`, `673f0a7` and `db08892` are on `main`, with that report as a docs-only follow-up commit on top. Later commits: `06d1300` (PHASE 1.3.1 brand/ecosystem pass) and this report (PHASE 1.3.1 documentation).
- Commits: `b80b8b2` (localization implementation), `673f0a7` (localized 404/test-count follow-up), `db08892` (CI homepage assertion correction), `06d1300` (PHASE 1.3.1 brand/ecosystem implementation and docs), this report (PHASE 1.3.1 verification and proposals).
- No pull request exists for this work; the user asked for a direct push to `main`.

## PHASE 1.3.1 — brand cleanup, ecosystem positioning and PHASE 1.4 proposals (2026-12-08)

**Status:** implemented and pushed to GitHub `main` in commit `06d1300`. GitHub Actions run **48043110698** passed all three jobs (Frontend, Backend, Docker). This is a copy/test/docs pass: it adds no authentication, database schema, API route, upload, publishing, profile or product capability. The PHASE 1.4 auth and project-ownership proposals below are design only and are not implemented. This REPORT section is a follow-up docs commit; the implementation and the ROADMAP/ARCHITECTURE/DATABASE/README updates are commit `06d1300`.

### What changed

- `apps/web/lib/i18n/dictionaries.ts` (EN/CS):
  - `footer.description`: now describes the current 3D model library and the future DIY project ecosystem, not a 3D-only catalogue.
  - `footer.phase`: states that the 3D model library is live and the project ecosystem is in preparation.
  - `footer.copyright`: corrected the brand and removed the exclusive “3D model library” suffix.
  - `home.eyebrow`, `home.lead`, `meta.homeTitle` and `meta.homeDescription`: updated to an honest “3D models today, connected DIY ecosystem next” position. The copy does not claim implemented PCB/firmware/AI/marketplace/accounts features.
- `apps/web/components/layout/site-header.tsx`: corrected the literal header mark from the incorrect spelling to `FORMNEXA`.
- `apps/web/lib/i18n/dictionaries.test.ts`: added two regression tests:
  - no `FORNEXA` or `Fornexa` string may appear in any user-facing English or Czech dictionary value;
  - both locales must describe the broader DIY ecosystem, not only a 3D model library.
- `docs/ROADMAP.md`: current status, PHASE 1.3.1 entry, updated local test count (**37 passed / 10 files**), Stage 1 status (“Foundation/library and i18n implemented; accounts/publishing planned”), and the brand typo in the roadmap prose.
- `docs/VISION.md`: corrected the section heading brand typo.
- `docs/ARCHITECTURE.md`: current status updated to PHASE 1.3.1; explicit note that the PHASE 1.4 authentication/ownership design is a proposal only and that no auth routes, sessions or user tables exist.
- `docs/DATABASE.md`: status updated to PHASE 1.3.1; explicit note that there are no schema changes and that the PHASE 1.4 auth/ownership design is not in the database.
- `README.md`: status and test count updated to the PHASE 1.3.1 pass (frontend 37 / 10 files).

### Verification (local, 2026-12-08)

- Frontend: `npm test` → **37 passed / 10 files**; `npm run lint` → **0**; `npm run typecheck` → **0**; `npm run build` → **success** (`/`, `/cs`, `/explore`, `/cs/explore`, `/models/[slug]`, `/cs/models/[slug]`, `/404`).
- Production copy smoke on the built app (`next start` on port 3100, mock API): `/` → **200**, header/hero/footer show `FORMNEXA` and “3D models today, a connected DIY ecosystem next”; `/cs` → **308** to `/cs/`, then **200**, header/hero/footer show `FORMNEXA`, “Dnes 3D modely, zítra propojený ekosystém DIY” and the Czech description; `FORNEXA` is absent from both. This confirms the copy is in the production render, not only in the source dictionaries.
- Backend: `pytest` → **61 passed, 1 skipped** (62 collected; the skip is the PostgreSQL marker, which passes separately against PostgreSQL 17). No backend code changed.
- `git diff --check` → clean.
- `git grep FORNEXA` over tracked files → only the negative assertion regex in the new test; no user-facing app or doc copy.
- GitHub Actions run **48043110698** for `06d1300`: **Frontend** (install, 37 tests, lint, typecheck, production build, homepage check), **Backend** (SQLite suite + PostgreSQL migration test) and **Docker** (API image + PostgreSQL 17 + health/data) all passed.

### Non-implementation boundary for this pass

No `/api/auth/*`, login/register UI, session table, password hash, user/ownership column, authorization middleware, email verification, password reset or admin feature was added. The current public API remains `/healthz`, `GET /api/models` and `GET /api/models/{slug}`; public data remains a read-only catalog. No migration or schema change was made.

---

## Part B — Technical proposal: PHASE 1.4 authentication (not implemented)

### B.1 Goal and non-goals

**Goal:** add a safe, revocable account foundation to the existing FastAPI/Next.js read-only catalogue, then use it only when publishing/editing is implemented. Authentication must not be bolted onto public content; it exists to gate future owned writes and, optionally, personal workspaces.

**Non-goals for this proposal:** do not implement login/registration, do not change the public read API, do not add user columns to `models`, do not add password hashes or session rows now, and do not build Creator Studio, payments or profiles in the same slice. Auth is the prerequisite; publishing is the first consumer.

### B.2 Recommended architecture

- **Keep a modular monolith.** Put auth in the existing FastAPI app (`app/api/auth.py`, `app/core/security.py`, `app/db/auth.py`) behind the existing Alembic versioning. Do not introduce a second auth service or microservice for a single-tenant catalogue.
- **Own sessions server-side.** Issue an opaque session ID (at least 256 bits from `secrets.token_urlsafe(32)`) stored hashed in the database. The browser receives only the opaque ID in a cookie. Server-side lookup gives immediate revocation, easy session listing and simple expiry; stateless JWTs are not needed for this scale.
- **Use first-party cookies, not localStorage.** The cookie should be `HttpOnly; Secure; SameSite=Lax` (Strict for the session if the UX allows), `Path=/`, with a bounded `Max-Age`/`Expires`. Prefer the `__Host-session` prefix in production when the cookie is host-only and `Secure`. Rotate the session ID on login and on privilege changes; revoke all sessions on password change/logout everywhere.
- **Keep API and web on one site origin** where possible (reverse proxy or same-domain deployment) so cookies are first-party. If they are split, use an explicit, reviewed CORS policy with credentials, exact origins, and the same cookie domain rules; avoid relying on `localhost` in production.
- **CSRF:** for cookie-based mutations, use `SameSite=Lax/Strict` plus a CSRF defense: either a double-submit token bound to the session or an `Origin`/`Sec-Fetch-Site` check plus custom header for JSON mutations. Do not accept state-changing requests based solely on a cookie.
- **No client-trusted identity.** Every ownership/authorization decision reads the user ID from the server-side session, never from a request body, query parameter or client-supplied “owner_id”.
- **OAuth/SSO:** optional later via `auth_identities` (provider, subject, linked email), but do not make it a prerequisite for email/password. Passwordless/OTP is a later option.

### B.3 Target data model (not in the database)

Proposed only, for the future phase:

- `users`
  - `id` BigInteger/UUID primary key.
  - `email` normalized (lowercase/trimmed), `NOT NULL`, unique index.
  - `email_verified_at` nullable.
  - `password_hash` nullable if passwordless/OAuth-only users are allowed; never plaintext.
  - `display_name` not null; optional `status` (`active`, `disabled`, `deleted`).
  - `created_at`, `updated_at`, `last_login_at` nullable.
- `sessions`
  - `id` primary key (or session token hash as key); `user_id` FK `users.id` with `ON DELETE CASCADE`.
  - `token_hash` unique (hash the opaque token before storing; never store the raw token).
  - `created_at`, `last_seen_at`, `expires_at`, `revoked_at` nullable.
  - optional `user_agent`, `ip` hashed/limited; privacy/minimization.
  - index on `user_id`, `expires_at`, `token_hash`.
- `email_verifications`
  - `id`, `user_id` FK, `token_hash` unique, `purpose` (`email_verify`, `password_reset`), `expires_at`, `consumed_at`, `created_at`.
  - one active token per purpose/purpose-user, hashed at rest; single use.
- `password_resets` (can share the token table with `email_verifications` by purpose)
  - `id`, `user_id`, `token_hash`, `expires_at` (short, e.g. 15–60 minutes), `used_at`, `requested_ip`/`requested_user_agent` optional, `created_at`.
- `auth_audit_events` (append-only)
  - `id`, `actor_user_id` nullable, `event_type` (`login`, `login_failed`, `logout`, `password_change`, `email_verified`, `session_revoked`, etc.), `ip`/`user_agent` optional, `created_at`, `metadata` JSON with no secrets/PII beyond what is necessary.
- Optional `auth_identities` for OAuth/SSO later: `(provider, provider_subject)` unique, `user_id`, email, created/updated.

Constraints: unique normalized email; unique session token hash; FK `ON DELETE CASCADE` for sessions/token rows; `expires_at` checks in SQL/application; no plaintext tokens; no password reset tokens in logs. If UUIDs are preferred, use them consistently; do not mix BigInteger public IDs with UUID token keys without a clear policy.

### B.4 API surface (proposal only)

All under `/api/auth` and rate-limited; existing public endpoints unchanged.

- `POST /api/auth/register` — validate email/password; create user and (optionally) send verification; return generic success/201 or 409 only after registration to avoid enumeration? Prefer generic response and rate limiting; if the UI needs “email already registered”, accept the enumeration trade-off deliberately.
- `POST /api/auth/login` — verify password in constant-time-ish fashion (Argon2 verification is naturally variable; add dummy hash for unknown users to reduce timing signals), issue session cookie, rotate session; return generic invalid credentials; set `Cache-Control: no-store`.
- `POST /api/auth/logout` — revoke current session; clear cookie; maybe revoke all for “log out everywhere”.
- `GET /api/auth/session` — return minimal public profile/display name, auth status, session expiry; never email/password hashes/tokens unless explicitly needed and minimized.
- `POST /api/auth/password/forgot` — always generic response; rate-limited; issue single-use reset token if the email exists.
- `POST /api/auth/password/reset` — validate token, set new password, revoke other sessions.
- `POST /api/auth/email/verify` — consume verification token.
- `POST /api/auth/password/change` — authenticated; require current password; revoke other sessions.
- Future: `POST /api/auth/mfa/*`, `GET /api/auth/sessions`, `DELETE /api/auth/sessions/{id}`.

Status codes: 200/201 success, 400/422 validation, 401 unauthenticated/invalid credentials, 403 authenticated but not allowed, 409 conflicts where the product explicitly exposes them, 429 rate limited, 503 for dependency failures. Do not leak whether an email exists unless the UX explicitly accepts that risk. Add `Cache-Control: no-store` and `Pragma: no-cache` on auth responses.

### B.5 Password, account and abuse controls

- **Hashing:** Argon2id (or a reviewed bcrypt cost) via `argon2-cffi`/`passlib` with per-password salt; tune parameters to the target hardware (memory/time/parallelism) and document them. Never log passwords, hashes, reset tokens or full session cookies.
- **Password policy:** minimum 12 characters (recommend 16 or use a breach-checked passphrase), maximum bounded to prevent DoS (e.g. 1024 bytes), no composition rules that punish long passphrases; check against a breached-password list via k-anonymity or a reviewed service if available.
- **Email:** verify before sensitive actions/publishing; send email via a reviewed provider; use single-use, hashed, expiring tokens; do not put tokens in referrer headers or logs.
- **Rate limiting:** per IP and per account/email, with progressive delays/lockout or CAPTCHA after repeated failures; protect registration, login, reset and verification endpoints; use a distributed store if more than one worker/replica. The current single-process dev setup is not sufficient for production.
- **Enumeration/timing:** generic error messages; uniform response shapes; dummy password verification for unknown users; avoid different status codes for “no such email” vs “wrong password”; rate-limit by both.
- **Session security:** rotate on login; idle and absolute expiry (e.g. idle 30–60 minutes, absolute 7–30 days, product-specific); bind to user-agent/IP only as a risk signal, not a hard requirement (mobile networks change); provide “log out all devices”; revoke on password change and account disable.
- **MFA:** later, TOTP or WebAuthn; store encrypted/OTP secrets; recovery codes hashed; do not enable before the base account/session model is stable.
- **Privacy/data:** minimize PII; store email normalized; retention for audit logs; export/delete support (GDPR/CCPA-style); anonymize or delete sessions/audit rows per policy; no data broker/selling; document lawful basis and retention.
- **Headers/transport:** HTTPS only, HSTS, `Secure` cookies, CSP, `X-Content-Type-Options`, `Referrer-Policy`, frame protection; secret manager; dependency scanning; structured logs with redaction.

### B.6 UI/routing proposal

- Add `/login`, `/register`, `/forgot-password` and `/account` (later) behind the existing locale strategy: `/` English default and `/cs/...` Czech; auth UI must be localized and preserve the original path/query after login.
- Keep public pages accessible without a session. Do not put auth in the root `proxy.ts` as a blanket redirect; use it only for known protected routes or rely on server components/API checks. Never trust a client-side “logged in” flag.
- Login form: email, password, error summary, submit, link to register/forgot; no password autocomplete issues; accessible labels/errors; progressive enhancement where practical.
- After login: return to the originally requested safe local path; reject absolute/external redirects (open-redirect prevention).
- Account page later: display name, email, sessions/devices, sign out all, password change, delete/export. Do not expose password hashes, reset tokens or full internal IDs unnecessarily.

### B.7 Integration with the existing stack

- **FastAPI:** Pydantic v2 schemas, dependency injection for the current session, service functions separated from routers, repository methods for users/sessions/tokens, transaction boundaries; use the existing Alembic and settings patterns. Add `Authorization`-independent cookie parsing; do not read cookies for public APIs.
- **Next.js:** server components may call a session endpoint or use server-side session checks; client components must not store tokens. The existing `proxy.ts` should only protect known future routes; it can forward the cookie and CSRF headers to the API, but the API remains the authorization authority. If using the API under a different origin, configure CORS credentials and cookie attributes explicitly.
- **Deployment:** reverse proxy/TLS; cookie `Domain` only if a real parent domain is intended; `Secure` in production; same-origin preferred; session store shared across workers (Postgres is enough at small scale; Redis if needed); no session state in the browser.
- **Observability:** log event type, user ID (internal), outcome, request ID; never passwords/tokens/full cookies; alert on spikes in login failures/429s; test failure modes.

### B.8 Acceptance criteria for the future phase

- Register/login/logout/session work end-to-end in EN and CS; invalid credentials are generic; existing users can log in after migration (or migration is explicitly not supported until designed).
- Cookie has `HttpOnly`, `Secure` in production, `SameSite` and `Path` as intended; CSRF blocks cross-site state changes; session rotation works; logout revokes server-side.
- Rate limiting, validation and password hashing are tested; no plaintext secrets in logs or DB; token hashes are unique and single-use where applicable.
- Auth is testable in CI (unit + integration with the real database), with a Playwright smoke for login/logout and a security test matrix (CSRF, expiry, revocation, unauthenticated protected route).
- Public pages and read APIs remain unchanged and accessible without auth; no new dependency on accounts for the catalogue.
- Rollback: sessions can be revoked; if auth is disabled in a future feature flag, the read path still works.

### B.9 Risks and open questions

- Email deliverability and reset flow are often the largest operational risk; use a reviewed provider and monitor bounces.
- Cookie/session topology across domains, proxies and Vercel-like hosting must be settled before implementation.
- Session store choice (Postgres vs Redis) depends on scale and revocation requirements; Postgres is adequate initially.
- User enumeration vs helpful UX is a product/legal decision; document the chosen policy.
- Password reset and account deletion require support/legal review; deletion may need anonymization rather than hard delete for audit/legal reasons.
- OAuth/SSO, MFA and organizations are later; do not let them block the first safe email/password slice.

---

## Part C — Project ownership model (no migrations, no implementation)

### C.1 Principles

- **Explicit ownership:** every project has exactly one owning account (the “owner”) in the target model. Ownership is a database fact and an authorization rule, not an inferred property from a token, slug or UI state.
- **Public visibility is separate from ownership:** a project can be public, unlisted/private or draft without changing who owns it. Public does not mean editable by visitors.
- **No anonymous or guest publishing:** creators must have an authenticated account. The current read-only catalogue has no ownership; that is a temporary limitation, not a permanent model.
- **Explicit collaboration:** sharing is an invitation with a role and an acceptance state; never assume editing rights from a shared link alone. (Shared links, if later used, are access grants with expiry, not ownership.)
- **Transfer is a deliberate, audited operation:** ownership moves from one account to another with acceptance; it is not a silent overwrite.
- **One owner, optional collaborators:** avoid multiple “co-owners” in the first version. If co-ownership is required, model it explicitly as roles plus a transfer/approval policy; do not rely on a list of owners with ambiguous precedence.

### C.2 Roles and permissions (proposed)

- **Owner:** can edit/publish/unpublish/delete/archive (subject to product policy), change metadata/assets/license, invite/remove collaborators, transfer ownership, view audit history.
- **Editor/Contributor (later):** can edit within explicit scopes, cannot transfer ownership or change billing/legal/ownership without owner approval; see their exact capabilities in the invite/role UI.
- **Viewer/reader (later):** can view a permitted project; no edits. Public readers do not need a role if the project is public.
- **Platform admin/moderator:** limited, audited ability to review reports/takedowns; not a hidden owner. Admin actions should be explicit and logged; avoid blanket ownership access.
- **Organization (later):** an organization can own projects and have member roles; personal accounts remain simpler for the first phase. Do not conflate a personal account with an organization.

Permission checks should be object-level and centralized: `can_read(project, user)`, `can_write(project, user)`, `can_publish`, `can_transfer`, `can_delete`. Public read may bypass ownership only for public content; private reads require an authenticated allowed role.

### C.3 Ownership and project lifecycle

- `projects.owner_id` references a user/account; `owner_id` is not null for a real project. The current `models.author_id`/`authors` is a provisional catalog attribution, not the target ownership model.
- Project states: `draft` (owner-only or explicit collaborators), `published` (public visibility unless configured otherwise), `archived` (read-only, remains discoverable if public), `removed`/`takedown` (moderation or owner request; preserve legal/attribution records where required). State transitions are audited.
- Publishing requires a valid slug/title/license/category (and any required fields); publishing does not transfer ownership.
- Visibility: `draft` (owner/collaborators), `private` (explicit invitees), `unlisted` (link-only, if supported), `public`. The current API has only a public/private-style visibility string; the target model should make the semantics explicit and testable.
- Deletion vs removal: owner deletion can archive/anonymize rather than hard-delete; published content may need takedown/expiry/legal hold. Preserve attribution and audit metadata where required; do not silently leave content attributed to a deleted account.
- Transfer: owner initiates, new owner accepts (or admin-only transfer with explicit audit and notification), old owner loses write/publish rights; collaborators may be transferred or reassigned by policy; the transfer is atomic and logged. Transfer should not be possible while there are unresolved moderation/legal holds.
- Abandoned projects: define a policy (e.g. no automatic ownership takeover; admin review only; notify owner; optional transfer after a long, documented process). Avoid automatic ownership change based on inactivity.
- Account deletion: allow export/download then account deactivation/deletion; decide project disposition: archive with anonymized owner, transfer to a steward/admin, or takedown. Published projects should not disappear without a documented choice; legal/licensing obligations may require retention.
- Shared accounts: discourage; if present, ownership is ambiguous. Do not allow multiple personal accounts to silently share one project without an explicit ownership/collaboration record.

### C.4 Data model proposal (not in the database)

- `users` as in B.3 (id, normalized email, status, timestamps).
- `projects`
  - `id`, `owner_id` NOT NULL FK `users.id` (`ON DELETE RESTRICT` or a documented cascade/anonymization policy).
  - `slug` unique per project namespace; `title`, `description`, `status`, `visibility`, `license_id`, category, timestamps.
  - `created_by_id`/`updated_by_id` optional audit fields; `published_at`, `archived_at`, `deleted_at` nullable.
  - optional `creator_id` for public identity; for the first phase owner and creator are the same account.
- `project_collaborators`
  - `project_id`, `user_id`, `role` (`editor`, `viewer`, `contributor`), `invited_by_id`, `invited_at`, `accepted_at` nullable, `status` (`pending`, `active`, `revoked`).
  - unique `(project_id, user_id)`; authorization checks status/acceptance; owner is not stored here (owner is authoritative).
- `auth_audit_events` / `project_audit_events` as appropriate: transfer, invite, role change, publish/unpublish, visibility change, delete/restore, ownership change. Include actor, target, timestamp, request ID, and non-sensitive metadata.
- Optional `organizations` and `organization_members` later; optional `project_owners` join only if multi-owner is explicitly required, with a primary owner and deterministic precedence.
- Current `models`/`authors` mapping: treat `authors` as display attribution, not accounts; a future migration would introduce users/projects and backfill ownership explicitly (seed data only today). If real user data ever exists, use additive migration, dual-read/dual-write or a documented cutover; no migration now.

### C.5 Authorization and security rules

- Enforce authorization in the API/server, not the browser. Every read of private data and every write must check the authenticated user and project role.
- Return 404 for resources the user cannot see where existence disclosure is sensitive; return 403 only when the product should reveal “exists but not allowed” (e.g. authenticated collaborator on a known project). Be consistent and document it.
- Prevent IDOR: never trust a client-supplied project/user ID for ownership; resolve from the session and object. Validate that a collaborator belongs to the project; prevent privilege escalation by role changes.
- Rate-limit login, registration, password reset, invites and publishing; validate/size-limit content; scan uploads later; use safe storage and controlled serving.
- Audit ownership/transfer/role/publish/delete events; make them append-only or tamper-evident; retain per policy; do not log secrets or unnecessary PII.
- Moderation: report/block/impersonation handling, license/attribution checks, and a takedown path. Ownership must not be a loophole for hosting unlawful content; platform terms/legal review apply.
- Backup/restore and data migration must preserve ownership and audit records; test restore with ownership constraints.

### C.6 Acceptance criteria for the future phase

- A project can be created only by an authenticated owner; exactly one owner exists and cannot be null for a real project.
- Owner can publish/unpublish/archive; public readers can view public content; non-owners cannot read private content or write; API returns consistent 404/403/401 behavior.
- Invite/accept/revoke works for a collaborator with a limited role; the owner cannot be silently demoted or removed; role changes are audited.
- Transfer requires new-owner acceptance, updates ownership atomically, notifies the old owner, and preserves audit history; old owner loses write rights immediately.
- Account deletion/export has a documented project disposition; no orphaned unpublished projects are silently dropped; public attribution/legal records are handled deliberately.
- Tests cover the full matrix: unauthenticated, owner, editor, viewer/collaborator, revoked invite, non-member, transfer in progress, deleted account, private/public visibility; plus a migration/rollback test if schema work is added.

### C.7 Explicitly not implemented

This section is a design proposal only. PHASE 1.4 implemented the authentication proposal (migrations `0002_auth`/`0003_sessions`, `users`, `sessions`, `auth_tokens`, `auth_audit_events`, and the login/session/password/reset/verification flow). PHASE 1.5.1 extends that with a minimal creator/project ownership layer and is recorded in Part E. This section remains the target design for roles, collaborators, transfer, moderation and a fuller project model; its "not implemented" list describes that fuller target, not the minimal PHASE 1.5.1 owner-scoped creator/project layer.

---

## Part D — PHASE 1.4.3 — authentication completion & CI delivery (final, 2026-12-08)

**Status:** implemented and committed to `main` as code commit `477f903572b64f32339f5d3bfaecd4c7d9876761`; verified by the local backend (124 passed / 1 skipped, 125 collected on SQLite; 125 passed / 0 skipped against PostgreSQL 17) and frontend (42 passed in 11 files) suites. GitHub Actions run `48299348447` (<https://github.com/Hacktor1/FORMNEXA/actions/runs/48299348447>) completed with all four jobs green: PostgreSQL 17 migrations, Docker API image/health, Frontend and Backend. This report update is a docs-only commit on top of the code commit. The authentication blocker set is closed: Argon2 is a pinned runtime dependency in every supported install path, login rejects unverified accounts without a session, sessions are independent across devices, idle/absolute expiry and revocation behavior are tested, production `NullEmailSender` cannot silently create a usable account, and the workflow runs lockfile/SQLite/PostgreSQL/frontend/build/Docker checks rather than skipping them.

**What was added**

- Migration `0002_auth` creates `users`, `auth_sessions`, `auth_tokens` and `auth_audit_events` with hashed opaque tokens, CSRF values, expiry/revocation columns, purpose and event-type check constraints, unique indexes and the expected FK/index set. It upgrades from `0001_init`; migration `0003_sessions` renames `auth_sessions` to `sessions`; both have `downgrade` steps and the chain is repeatable.
- `app/services/auth.py` owns the database invariants: session lookup with idle/absolute expiry and rotation, single-use token lookup/consumption, audit insertion, password verification and user-session revocation.
- `app/api/auth.py` adds `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/session`, `POST /api/auth/password`, `POST /api/auth/password/forgot`, `POST /api/auth/password/reset` and `POST /api/auth/email/verify`.
- `app/schemas/auth.py` validates e-mail normalization, password byte length and password confirmation rules; responses never expose password hashes or raw tokens.
- `app/services/email.py` already had a `NullEmailSender` that raises `EmailDeliveryError`; registration/reset roll back or remove the partial token and return `503` rather than pretending delivery.
- Rate limiting and audit events are wired into the routes; the limiter is per-process and is documented as such.
- PHASE 1.4.3 adds Argon2id as an explicit pinned dependency (`argon2-cffi==25.1.0`) in `apps/api/pyproject.toml`, the root and API `uv.lock` files and `requirements.lock.txt`; all four installation paths resolve it. Login now refuses `email_verified_at IS NULL` with `403`, `Cache-Control: no-store` and no `Set-Cookie`, after the same password check that produces the generic `401` for unknown accounts and wrong passwords. Sessions no longer rotate on login: each login creates an independent row, logout revokes only that row, password reset revokes all, and password change revokes every session and then issues a fresh current-device session. Idle and absolute expiry remain enforced in `find_session`; regression tests cover two devices, logout-only-current, reset-all, change-all-plus-fresh-current, and both expiry modes. CSRF is enforced on both documented password-change paths and the current session is preserved when a change is rejected. Production registration with a `NullEmailSender` returns `503` and leaves no user/token; the frontend exposes the verification-required state and a resend action.

**Verification**

- `tests/test_auth.py` (48 tests) covers generic registration/duplicate/unknown-login responses, Argon2id hashing, token hashing, session rotation/revocation, idle expiry, CSRF enforcement, single-use and expiry for verification/reset tokens, reset revocation of all sessions, other-token invalidation on reset, password-change rotation/invalidation and same-password rejection, production `__Host-`/`Secure` cookie flags, `503` rollback without an e-mail sender, the `429` wiring and audit-safe responses. The PHASE 1.4.3 additions cover unverified login (`403`, no cookie, no user/email in the response, still generic `401` for unknown/wrong), inactive accounts and existing-session revocation, independent two-device sessions, logout-only-current, reset-all, password-change-all-plus-fresh-current, both idle and absolute expiry paths, production `NullEmailSender` registration, and the CSRF alias for password change.
- `tests/test_migrations.py` expects revisions `0002_auth` and `0003_sessions` in the legacy-rename test and now `0004_creators_projects` as the current head in the PostgreSQL roundtrip; it asserts the auth tables exist and are empty after a fresh upgrade, and the PostgreSQL 17 test performs upgrade, downgrade/re-upgrade and auth-constraint checks.
- Full backend suite: 124 passed, 1 skipped (125 collected) on SQLite; the skipped test is the PostgreSQL marker. With a reachable PostgreSQL 17 URL the full suite passes 125/0 in 14.72s. The explicit `-m postgres` run passes the migration test against PostgreSQL 17 in the independent CI job. Frontend: 42 passed in 11 files, with typecheck, lint and production build clean. CI run `48299348447`: Backend job green (lockfile check + SQLite tests), PostgreSQL 17 migrations job green (migration marker), Frontend job green (test/lint/typecheck/build/homepage), Docker job green (image build + API health/data against PostgreSQL 17).
- Docs updated: `.env.example` (public URL, session TTLs, e-mail modes/SMTP), `docs/SECURITY.md` (authentication surface, config, verification table, production email behavior, residual risks), `docs/ARCHITECTURE.md` (login/session/password behavior), `docs/ROADMAP.md` (PHASE 1.4.3 status and current test counts), `README.md`, `REPORT.md` (this section) and the CI workflow (lockfile check, separate PostgreSQL 17 job, Docker build/run).

**Not implemented / not verified**

- No content ownership, authorization, roles, profiles, e-mail changes, account deletion/export or MFA.
- No shared/rate-limit backend; the app limiter is per-process.
- Production email delivery against a real SMTP provider, production deployment, local Docker/compose-up and load testing remain outside this environment. GitHub Actions run `48299348447` is green for all four jobs, including the PostgreSQL 17 migration job and the Docker API/health/data job; the Docker API was also built and run locally under Podman (migrations complete to `0003_sessions`, `/healthz` 200, 4 models, pagination/404/422 correct, registration with no SMTP returns `503` with zero users/tokens). This report update is a docs-only commit on top of code commit `477f903572b64f32339f5d3bfaecd4c7d9876761`.

---

## Part E — PHASE 1.5.1 — creator identity & project ownership (final, 2026-12-09)

**Status:** implemented, committed and verified on GitHub. Final implementation commit: `b17e0358022745cce4978b1049d661f0681e2e75` (`b17e035`). GitHub Actions run: `48335866795` — <https://github.com/Hacktor1/FORMNEXA/actions/runs/48335866795> — all four jobs passed: Backend, PostgreSQL 17 migrations, Frontend, and Docker API image/health/data. This report is a docs-only follow-up on top of that commit. The earlier implementation commit `1e2cbc6` added the feature; `69e9404` corrected the PostgreSQL test expectation to the new head, and `b17e035` fixed the PostgreSQL downgrade path. The first two CI runs (`48335034319` and `48335320281`) failed for those test/downgrade issues and were replaced by the green final run.

**What was added**

- **Creator identity:** extended the existing public `authors` table rather than adding a duplicate `Creator` table. `0004_creators_projects` adds nullable `slug` (unique index), nullable `website`, and nullable unique `user_id` (FK `users.id` ON DELETE CASCADE), so one account owns at most one profile. Legacy authors keep `NULL` slugs/user ids and remain valid for existing `models.author_id` references. API: `POST /api/creators`, `PATCH /api/creators/me`, `GET /api/creators/{slug}`. Public DTOs are allowlisted and exclude email, password hashes, user ids, sessions and CSRF tokens.
- **Project ownership:** added the `projects` table with `owner_user_id` (users CASCADE), `creator_author_id` (authors RESTRICT), nullable `upstream_project_id` (self-FK RESTRICT), `status` (`draft`/`published`), `visibility` (`private`/`unlisted`/`public`), title/summary/description, timestamps and indexes including `ix_projects_status_visibility`. New projects default to `draft`/`private`; the create schema rejects `status`/`visibility` (`extra_forbidden` → 422). API: `POST /api/projects`, owner `GET/PATCH/DELETE /api/projects/me/{slug}`, explicit `POST /api/projects/me/{slug}/publish` and `/unpublish`, and public `GET /api/projects` plus `GET /api/projects/{slug}`. Ownership is enforced in the SQL query by `owner_user_id = session user`, not by a Python post-check; foreign/nonexistent resources return 404, unauthenticated writes return 401, and public listing requires `status='published' AND visibility IN ('public','unlisted')`. Published `unlisted` projects are hidden from listing/search but reachable by direct URL per the documented policy; private/draft never leak publicly.
- **Frontend:** added public `/creator/[slug]`, `/creator/edit`, `/workspace`, `/workspace/projects/new`, `/workspace/projects/[slug]/edit`, `/projects` and `/projects/[slug]` with `/cs` mirrors, EN/CS dictionaries, server/client API clients, a same-origin `/api/[...path]` proxy, empty states and status/visibility badges. Anonymous users are redirected from workspace/creator-edit; private pages are dynamic/no-store. User-generated text is data, not translated.
- **Tests:** 22 new creator/project ownership and isolation tests plus migration-head assertions, covering cross-account 404s, empty `/projects/me` for another user, private/draft isolation, unlisted listing vs direct access, publish/unpublish transitions, duplicate slug/creator 409, forged `owner_user_id`/`visibility`/`status` 422, CSRF on content writes, and exact public DTO key sets (no email/user id/session/CSRF).
- **Docs:** updated `ARCHITECTURE.md` (section 2.9 decision, limits, current-vs-target), `DATABASE.md` (authors/project tables, `id_sequences`, indexes, seed counts, verification and proposed-model boundary), `SECURITY.md` (authorization/content-ownership section and verification matrix), `ROADMAP.md` (PHASE 1.5.1 entry and current position), `README.md` (capabilities/API/tests/status) and this report.

**Verification**

- Local backend: **146 passed, 1 skipped** (147 collected) on SQLite; the skipped test is the PostgreSQL marker. The explicit `-m postgres` migration test passes in its CI job; a full 147/0 run requires a reachable PostgreSQL URL and was not performed here.
- PostgreSQL 17 migration roundtrip: **1 passed** in the independent CI job after the dialect-specific downgrade fix (SQLite uses a batch rebuild because it cannot drop a column that participates in a foreign key; PostgreSQL drops columns directly).
- Frontend: **42 passed** in 11 files; lint, typecheck and production build clean; homepage `/cs` checks pass.
- GitHub Actions run `48335866795` is green for all four jobs, including the Docker build + PostgreSQL 17 API health/data check and the PostgreSQL 17 migration job.
- `git diff --check` clean before the final commits; no secrets, `.env`, database files, `node_modules`, `.next` or `.venv` are staged.

**Not implemented / limitations**

- No uploads, file serving, previews from real 3D files, Creator Studio versions/components/BOM/build guides/discussions, roles, collaborators, organizations or team permissions. PHASE 1.6 is intentionally not started.
- Minimal browser E2E was not run; verification is API/test-level plus production SSR/HTML checks. A full Playwright flow through creator save, project create/publish/delete should be added before the next phase.
- No production deployment, load testing, backup/restore drill or monitoring was performed; the local Docker daemon is not usable, so Docker/PostgreSQL verification is CI-only in this environment.
- `unlisted` direct URL is a deliberate documented policy, not a security boundary against a leaked link; private/draft remain inaccessible.

---

## Part F — PHASE 1.5.2: secure project asset upload and delivery

**Status:** implemented, committed, pushed and verified on GitHub. Implementation commit `dd44782c7ddab75addc66b18fa3b88fec3321382` (`dd44782`), CI/config fix commit `869999d8dc34ff9231c230e7d28d42a3074b8ee4` (`869999d`). Final green CI run `48365863154` targets `869999d` and has all four jobs successful: Backend (Python), Docker (API image), Frontend (Next.js), PostgreSQL 17. The first attempt (`48365114422`) failed for two concrete reasons fixed in `869999d`: the PostgreSQL CI URLs contained `***` placeholders instead of the documented dummy password, and `Dockerfile.api` created the non-root `appuser` after `chown -R appuser:appuser /app`. No storage files were committed: `git ls-tree -r dd44782 --name-only | grep '^apps/api/storage/'` is empty.

**Implemented**

- **Metadata-only storage:** new `ProjectAsset` rows carry project/owner/status, MIME, byte size, SHA-256, original name, order and timestamps. File bytes live in a local `AssetStorage` root (`FORMNEXA_ASSET_STORAGE_ROOT`, default `storage/assets`) outside the web root and are never inserted into PostgreSQL. `AssetStorage` is a small abstraction (`save/open/delete/exists`) for a later S3-compatible backend.
- **Migration:** Alembic `0005_project_assets` creates `project_assets` with owner/project/status checks, indexes and the existing `id_sequences` row; the downgrade drops the table. PostgreSQL 17 and SQLite roundtrips pass in CI.
- **Uploads:** allowed STL (ASCII/binary), 3MF, GLB, JPEG, PNG and WebP. Validation is content-based: magic bytes plus extension allowlist (never trust `Content-Type`), exact-format structural checks, 50 MB per file with one-byte overshoot, and a 1 GB per-account quota with a clean 409/422 on quota overflow. 3MF is inspected as a ZIP header/content without extraction; STL/GLB validation rejects malformed payloads; SVG, executables and other extensions return 422.
- **API:** owner `GET/POST/PATCH/DELETE /api/projects/me/{slug}/assets` (auth + CSRF + SQL ownership), public `GET /api/projects/{slug}/assets`, and public download/preview endpoints. Every public request re-checks the project's current `status`/`visibility`; private/draft projects and foreign accounts return 404, unauthenticated writes return 401/403, and public DTOs expose no storage key, filesystem path or owner id. Download headers are safe (`Content-Disposition`, `X-Content-Type-Options: nosniff`, no inline HTML/SVG), and preview is restricted to image/GLB formats.
- **Delete/cleanup:** deleting a project or asset removes metadata first and storage best-effort; a failed storage removal leaves no public route for the bytes (the row is gone), and storage smoke tests leave the tree clean.
- **Frontend:** workspace asset manager (upload, metadata edit, delete, quota/status errors), public asset gallery/download/preview, shared API clients, EN/CZ dictionaries, `<img>` previews, and a smoke regression test. Workspace edit and public detail pages wire the manager/grid in.

**Files**

- New API: `apps/api/app/api/assets.py`, `apps/api/app/schemas/asset.py`, `apps/api/app/services/asset_service.py`, `asset_delivery.py`, `asset_validation.py`, `storage.py`, `apps/api/app/db/alembic/versions/0005_project_assets.py`, `apps/api/tests/test_project_assets.py`.
- Modified API: `apps/api/app/api/__init__.py`, `projects.py`, `app/db/models.py`, `app/core/config.py`, `app/services/content.py`, `apps/api/tests/conftest.py`, `tests/test_migrations.py`.
- New frontend: `apps/web/components/projects/project-asset-grid.tsx`, `project-asset-manager.tsx`, `project-asset-manager.test.tsx`.
- Modified frontend: `apps/web/lib/api.ts`, `lib/client-api.ts`, `lib/server-api.ts`, `lib/i18n/dictionaries.ts`, `components/ui/icon.tsx`, `components/pages/project-detail-page.tsx`, `project-edit-page.tsx`.
- Infrastructure/CI: `infrastructure/docker/Dockerfile.api` (appuser before `chown`, writable `/app/storage/assets`), `infrastructure/docker/docker-compose.yml` (`FORMNEXA_ASSET_STORAGE_ROOT`, `formnexa_assets` volume), `.github/workflows/ci.yml` (PostgreSQL 17 full suite + migration job with the documented dummy password), `.gitignore` (`apps/api/storage/`).
- Docs: `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/SECURITY.md`, `README.md`, `docs/ROADMAP.md` and this report.

**Verification**

- SQLite backend: **162 passed, 1 skipped** (163 collected), including all **16** asset tests; the skipped test is the PostgreSQL marker.
- PostgreSQL 17 CI job: full suite (`-m "not postgres"`) plus migration tests, all green in run `48365863154`; the independent migration job also passes.
- Frontend: **44 passed** in 12 files; `tsc --noEmit`, `eslint . --max-warnings 0` and `next build` clean; `/cs` homepage checks pass.
- Docker CI job: API image builds, starts as the non-root user, `/healthz` returns `{"status":"ok",...}`, and `/api/models` returns 4 models; run `48365863154` is green for all four jobs.
- `git diff --check` clean; no secrets, `.env`, database files, `node_modules`, `.next` or `.venv` are staged; the 22 generated storage files remain untracked/ignored.

**Not implemented / limitations**

- No malware scanning/quarantine, no signed URLs, no S3-compatible backend, no ZIP/3MF extraction, no model/library uploads, no asset versioning/reordering beyond metadata update, no full Creator Studio, PCB/firmware/AI/marketplace/manufacturing, roles/collaborators, production deployment, load testing, backup/restore drill or monitoring. The local Docker daemon is not usable in this environment, so Docker/PostgreSQL verification is CI-only; it is green, but not run here.
- `unlisted` direct URL remains a documented policy, not a security boundary against a leaked link; private/draft assets stay inaccessible.
- Minimal browser E2E was not run; verification is API/test-level plus production SSR/HTML checks. A Playwright flow through upload → edit → delete and public download should be added before the next phase.

---

## PHASE 1.6 — Project Experience & Creator Workspace (implemented)

**Status:** implemented, committed and pushed to `main`; PHASE 1.6 is closed after the independent audit fixes, the final Creator-profile route guard and a green CI run. The phase finished the agreed workspace, project-detail, creator-profile and Explore work on the existing PHASE 1.5.1/1.5.2 data and API contracts. Strict scope limits were respected: no PCB/firmware, BOM/components, marketplace/payments, AI Studio, manufacturing, follow/followers, comments/discussions or versioning/forking.

### Implemented functionality

- **My workspace:** `/workspace/projects` and `/cs/workspace/projects` reuse `WorkspaceProjectsPage`; Draft/Published plus status/visibility filters, pagination that preserves filters, owned `ProjectCard`s, first-run/filtered/empty/error states and clear draft/private/unlisted/public badges. `/workspace` keeps owner counts and recent projects; creation, editing and asset management remain reachable. All data comes from `fetchMyCreator`/`fetchWorkspace`/`fetchMyProjects`; no fake analytics.
- **Project detail 2.0:** `/projects/[slug]` presents creator identity, description, metadata, sticky Overview/Description/Files sections, status/visibility badges and owner-only `ProjectActions`. `ProjectAssetGrid` provides safe GLB/image previews and downloads, neutral placeholders for unsupported formats (no fake previews), a downloadable file table, empty states and truncated SHA-256. Owner-only edit/delete/publish/unpublish and asset actions remain backend-enforced.
- **Creator profiles:** `/creator/[slug]` shows the public profile, published-only project count, a 12-per-page project grid, empty state and owner-only edit-profile action. Public responses expose only the seven safe creator fields; private/draft projects and email/user ids/sessions are excluded.
- **Explore & discovery:** `/explore` is unified with a `view=models|projects` URL state, model and real project feeds, category/content-type filters, search query and pagination. `/projects` adds content-type pills and resets pagination on change. All new strings are EN/CS; `/explore` and `/projects` are linked.
- **Catalog metadata:** migration `0006_project_catalog` adds nullable project category/license FKs, indexes and an `updated_at` index; the project form assigns them from `/api/projects/catalog`. API create/update/clear and public metadata tests cover this.

### Important changed files

- API: `apps/api/app/api/creators.py`, `projects.py`, `workspace.py` (new), `app/db/models.py`, `schemas/content.py`, `services/content.py`, migration `0006_project_catalog.py`, `tests/test_projects.py`, `tests/content_helpers.py`, `tests/test_migrations.py`, `tests/test_project_assets.py`.
- Web: `workspace-page.tsx`, new `workspace-projects-page.tsx` and its test, `project-detail-page.tsx`, `creator-profile-page.tsx`, `explore-page.tsx`/test, `projects-page.tsx`/test, `project-form.tsx`, `project-asset-grid.tsx`, `search-bar.tsx`, `lib/explore-href.ts`, `lib/api.ts`, `lib/client-api.ts`, `lib/server-api.ts`, `lib/i18n/dictionaries.ts`, `lib/workspace-auth.ts`, components/layout/site-header.tsx, workspace route wrappers, `app/cs/workspace/projects/page.tsx`, and the new `app/workspace/projects-new-route.test.tsx`.
- Docs: this report, `README.md`, `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`.

### Database changes

Only additive `0006_project_catalog` (down from `0005_project_assets`): nullable `projects.category_id`/`license_id` with `ON DELETE SET NULL`, indexes on both and on `updated_at`; SQLite batch rebuild preserves rows. No new entities, no destructive data changes.

### Tests and results

- Backend SQLite: **167 passed, 1 skipped** (168 collected), including the new public-creator isolation test and catalog assignment/clearing coverage; skipped test is the PostgreSQL marker.
- Backend PostgreSQL 17 (local scratch container): full suite **168 passed**; migration marker **1 passed**.
- Frontend: **88 passed** in 20 files, including workspace filter/pagination/empty/error, no-creator setup and 401/error states, Explore project view/content types/empty/error, `/projects` content-type filtering, creator/project isolation, and the new direct new-project route guard tests.
- `npx tsc --noEmit`, `eslint . --max-warnings 0` and `next build` clean; production homepage checks pass in CI.
- CI run `48564269662`: all four jobs successful — Docker (API image), Backend (Python), PostgreSQL 17, Frontend (Next.js). Docker image build/health and `/api/models` data checks, full PostgreSQL suite/migrations and production homepage checks are green.

### Commit / CI

- Implementation commits: `785fe00` (API: catalog metadata, workspace summary and tests), `6c61e8b` (web: workspace filters, project detail, creator profiles and Explore discovery) and `b46713b` (workspace/project-detail/creator-profile tests).
- Audit fixes: `0b6be05` (owner assets via the authenticated owner endpoint on private/draft projects) and `dd9a6286cbcfc43cb3d264ea41d8a0a2d50a3900` (`dd9a628`, workspace creator-setup/error states, asset load-error state and EN/CS regression coverage).
- Final Creator-profile route guard: `ef76b389a69077a0de3bc97cfbee2324d56c24cb` (`ef76b38`) replaces `requireSession` with `requireCreatorProfile` on both `/workspace/projects/new` and `/cs/workspace/projects/new`; the helper reuses `requireSession` and `fetchMyCreator`, redirects to localized `/creator/edit` when no profile exists, and maps a 401 creator lookup to the localized login with the original path preserved. `dd9a628` was the audit-fix code commit; `ef76b38` is the final guard commit.
- CI run: `48564269662` — https://github.com/Hacktor1/FORMNEXA/actions/runs/48564269662 — conclusion `success`; all four jobs green: PostgreSQL 17, Backend Python, Frontend Next.js and Docker API image. The earlier `48557446818` run covers `dd9a628` and is also green; the earlier `48436000662` run covers `0b6be05` and is also green.

### Final audit fixes (closeout)

**1. Private/draft project asset loading**
- `0b6be05` routes owner views through the existing `fetchOwnedProjectAssets()` and keeps the public endpoint for everyone else; no API authorization or visibility check was weakened.
- `dd9a628` separates asset load failures from a genuinely empty manifest and renders an EN/CS retryable `ErrorState` instead of an empty gallery.
- Coverage: owner opens a private draft with uploaded assets and sees previews/downloads/file manifest; public projects still use the public endpoint; owner/public endpoint calls are not mixed; anonymous/foreign API access remains 404/isolated; CS owner manifest and CS asset-error states covered.

**2. Workspace for accounts without a Creator profile**
- `dd9a628` detects a null `fetchMyCreator()` result, shows a localized first-time Creator setup state with a `/creator/edit` link, and hides New Project/new-project actions until the profile exists. It does not create a profile with fabricated data. With a profile, the existing dashboard and project creation actions are preserved.
- Coverage: EN/CS no-creator setup, no misleading New Project action, creator profile normal dashboard, 401 login state, workspace 500 error state without internal error leakage.

**3. Workspace dashboard error handling**
- `dd9a628` catches workspace/creator failures during server rendering; 401 maps to the login state and other failures map to a retryable error state. The page no longer throws an unhandled server-render failure, and internal API errors are not exposed to the user.

**4. Direct new-project route Creator-profile guard**
- `ef76b38` adds a `requireCreatorProfile()` helper and replaces `requireSession` with it in both `/workspace/projects/new` and `/cs/workspace/projects/new`. The helper reuses `requireSession`, then calls the existing `fetchMyCreator()`; a null result redirects to the localized setup page (`/creator/edit` EN or `/cs/creator/edit` CS), while a 401 from that lookup redirects to localized login with the original path preserved. No profile is created automatically, and backend project-creation authorization is unchanged.
- Coverage: new `apps/web/app/workspace/projects-new-route.test.tsx` with 6 tests — anonymous EN/CS login redirects with the original path, creator-profile EN/CS form rendering, and no-creator EN/CS redirects to `/creator/edit` or `/cs/creator/edit` with no project-creation form rendered. Backend `test_project_requires_a_creator_profile` still asserts 409 for project creation without a profile.
- Verification: backend SQLite **167 passed, 1 skipped**; PostgreSQL 17 full **168 passed** plus migration marker **1 passed**; frontend **88 passed** in 20 files; `tsc`, ESLint and `next build` clean; local Podman API image build + `/healthz` + `/api/models` (4 models, including `smart-lock`) green; CI run `48564269662` all four jobs green.

### Remaining limitations

- `/projects` remains project-only while `/explore` offers both views; they are linked, not merged into one route.
- No unified Create studio, model/library upload, full Creator Studio, recommendations/ratings/follows or content translation.
- Workspace error/empty states are UI-only; ownership/visibility remains backend-enforced.
- PostgreSQL 17 suite/migrations and the production build are verified locally and in CI; Docker image build/health is verified in CI and locally with Podman (local Docker daemon not used).

---

## PHASE 1.8A — Model Ownership & Lifecycle API (implemented)

**Status:** implemented, committed, pushed and verified on GitHub. Implementation commit `69cabbbba10726983ca33efec575c2728a37366d` (`69cabbb`); CI run `48796314814` — https://github.com/Hacktor1/FORMNEXA/actions/runs/48796314814 — all four jobs green. Report commit `87c3ad785eddc897fd4b256907ea8753331d6f9b` (`87c3ad7`); CI run `48796622522` — https://github.com/Hacktor1/FORMNEXA/actions/runs/48796622522 — all four jobs green.

**Scope:** additive reversible migration `0007_model_ownership_lifecycle` adds nullable `models.owner_user_id` (FK users, ON DELETE CASCADE), constrained `status` (`draft`/`published`) and `visibility` (`private`/`public`/`unlisted`) with indexes, and `model_files.mime_type`/`purpose`/`is_current`/`superseded_at` with purpose and current/superseded checks. Legacy seed models remain published/public with NULL ownership; new models default draft/private. API: owner `POST/GET /api/models/me` (with `q`, `status`, `visibility`, `category`, `limit` and `offset`), `GET/PATCH/DELETE /api/models/me/{slug}`, `POST /api/models/me/{slug}/publish` and `/unpublish`; public `GET /api/models` and `/api/models/{slug}`. Ownership comes only from the session and is part of the SQL predicate; foreign/nonexistent models return 404. Public listing requires published/public; public detail accepts published/public/unlisted; drafts/private and foreign models return 404. Unpublish sets draft/private. Publish requires title/description and a current primary GLB/GLTF file and returns 409 otherwise; there is no upload endpoint and no fake file. Public DTOs omit owner ids, storage paths, checksums, sessions and CSRF.

**Tests:** `tests/test_model_ownership.py` adds 17 tests covering anonymous/non-Creator access, CSRF, cross-owner read/update/delete/publish 404, forged owner/status/visibility 422, draft/private leakage, public/unlisted behavior, unpublish, incomplete publish 409, legacy immutability, DTO isolation and owner-list filters. SQLite full suite **185 passed, 1 skipped** (186 collected); PostgreSQL 17 full suite **186 passed** plus migration marker **1 passed**; frontend **88 passed** in 20 files; lint/typecheck/build clean. Docker image built and run against PostgreSQL 17: `/healthz` OK, `/api/models` returns 4 public models, anonymous `/api/models/me` returns 401.

**CI:** run `48796314814` is green for Backend, PostgreSQL 17, Frontend and Docker. Known limitations: no uploads/file serving/thumbnails/scanning/signed URLs; legacy NULL-owned seeds are curated and non-editable; unlisted direct URL is policy, not leak protection; no roles/collaborators/versioning/Creator Studio; no production deployment/load/backup drill or browser E2E.

Full report: [`docs/PHASE_1.8A_REPORT.md`](docs/PHASE_1.8A_REPORT.md).

### Post-implementation review fix (ea77b54)

Independent review found a real runtime defect: `model_summary()` used `LicenseSummary` without importing it from `app.schemas.content`, so any owner model with a license failed with `NameError` on owner create/read/list. It also found that `update_model()` updated `license_id`/`category_id` but not the SQLAlchemy relationship attributes; with `expire_on_commit=False`, PATCH returned stale license/category values.

Fix commit `ea77b544a6e0bb73ce5377c1cc7f545a24a2dfef` (`ea77b54`) imports `LicenseSummary`, assigns the resolved `license`/`category` relationships, and adds regression tests for license create/list/detail and PATCH, category PATCH, owner-list status/visibility filters, unknown category, unpublish on draft (409) and publish on an already-published model (409). Regression proof: removing the import made the license regression test fail with `NameError: name 'LicenseSummary' is not defined` at `model_summary()`.

Verification: SQLite **190 passed, 1 skipped** (191 collected); PostgreSQL 17 **190 passed** (`-m "not postgres"`) plus **1 passed** migration marker (`-m postgres`) = **191 total**; `model_lifecycle.py` coverage **94%** (remaining misses are no-file public file/preview branches and publish success, the latter intentionally untestable without a real upload because 1.8A forbids fake files); frontend **88 passed in 20 files**, lint/typecheck/build clean, production EN/CS homepage checks pass; Docker image rebuilt/run against PostgreSQL 17 with `/healthz` 200 and `/api/models` 200 (4 public models). CI run **`48809797506`** — https://github.com/Hacktor1/FORMNEXA/actions/runs/48809797506 — targets `ea77b54` and is green for all four jobs. API contract and security rules are unchanged.

---

## PHASE 1.8D — Public Model Experience & Library Integration

**Status:** implemented locally; final commit and CI run are recorded after push. PHASE 1.9 has not started.

**Scope:** connect the Creator workflow to the public library so published GLB/GLTF models can be discovered, opened and downloaded by visitors. No model conversion, thumbnails, malware scanning, signed URLs/S3 storage, marketplace, AI or full Creator Studio features are added.

### Implemented

- Public model detail (`/models/[slug]` and `/cs/models/[slug]`) renders a real `@google/model-viewer` instance when `preview3d.url` exists, opens it directly, and falls back to the existing media/thumbnail treatment for STL/3MF without pretending conversion is possible.
- File table exposes safe download and preview actions when the public URLs exist; author names link to `/creator/{author_slug}` when the author has a slug; EN/CS labels cover download, preview, unavailable preview and the updated preview note.
- Public list/detail responses include additive `author_slug`; all other public DTO fields and visibility rules remain unchanged. Storage keys, paths, checksums, owner ids, internal file purposes and session data remain excluded.
- API tests cover public GLB detail, STL-only download, unpublish revocation of public preview/download, owner access after unpublish, unlisted/list behavior and safe public URLs.
- Browser E2E covers Explore → public detail → Czech detail, plus an optional configured GLB model that asserts the viewer loads, download/creator links exist and no viewer error is shown.

### Verification

- Backend SQLite: **217 passed, 1 skipped** (218 collected; PostgreSQL marker skipped).
- Frontend unit: **104 passed in 23 files**; typecheck, ESLint and production build clean.
- Real browser E2E against a production `next start` instance: **2/2 passed** with `E2E_GLB_MODEL=e2e-triangle` and a valid exported triangle GLB. The API `_glb()` fixture is a structural contract fixture, not a browser-presentable scene.
- Full API suite includes 1.8B lifecycle/upload/visibility coverage plus the new 1.8D public-detail/no-preview/unpublish tests.
- `local-projects/` is an untracked local user archive and is intentionally not committed.

### Known limitations

- No model conversion: STL/3MF do not get a fake 3D preview.
- No thumbnail generation, malware scanning, signed URLs, S3/object storage or model versioning.
- Optional Playwright E2E is not wired into the existing CI workflow; it is run locally against a seeded public model.
- No production deployment, load test, backup drill or accessibility audit in this pass.

### Commit / CI

- Implementation commit: `ec214d8a5355fc980cc2345983e49c7392a9032a` (`ec214d8`) on `main`.
- GitHub Actions run: `48894743464` — https://github.com/Hacktor1/FORMNEXA/actions/runs/48894743464 — conclusion `success`; all four jobs green: Backend (Python), PostgreSQL 17, Frontend (Next.js) and Docker (API image).
- This REPORT section is updated in a follow-up docs commit after the green run.
