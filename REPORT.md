# Verification report — FORMNEXA (PHASE 0 final cleanup + PHASE 1 + PHASE 1.2 + PHASE 1.2.1 + PHASE 1.3 localization + docs-only vision/architecture pass)

**Date:** 2026-12-08 (the PHASE 1.2 work itself is dated 2026-12-07)
**Scope:** FORMNEXA PHASE 0 final cleanup, the first PHASE 1 delivery (design system, unified navigation, homepage, Explore discovery, model cards, production database-password guard and environment/docs consistency), the PHASE 1.2 model detail / 3D preview / pagination delivery, the PHASE 1.2.1 audit hardening (public API visibility filtering, model detail 404-vs-error flow, 3D listener lifecycle, search metadata correction and regression tests), the **PHASE 1.3 localization delivery** (English default + Czech `/cs`, locale routing, shared catalogs, localized metadata/canonical/hreflang, Czech pluralization, language switcher and a localized 404), and a **documentation-only** pass that expands FORMNEXA from a 3D model library into a global DIY ecosystem. PHASE 0 is closed; PHASE 1, PHASE 1.2, PHASE 1.2.1 and PHASE 1.3 are implemented and verified. Accounts, uploads and creator publishing remain planned (see `docs/ROADMAP.md`). The vision/architecture/database pass adds no product functionality.
**Status:** PHASE 0 verified by commit `5ed4288` (run 47881621814) and the earlier CI fix commit `ef178f2` (run 47867928706). PHASE 1 first delivery implemented in commit `e650955`; PHASE 1.2 implemented in commit `7a1fe9d` (model detail, 3D preview slot, pagination, 404 handling). PHASE 1.2.1 is implemented and verified: code commit `e59b166`, GitHub Actions run 47948769282 (all three jobs passed). **PHASE 1.3 is implemented and verified on GitHub:** implementation commits `b80b8b2` and `673f0a7` are on `main` at `db08892`, with a docs-only follow-up commit recording this report; the first CI run for this delivery (48036466039) failed only because its stale homepage assertion still expected the old Czech default, and the corrected check in `db08892` produced a green run 48037026830 with all three jobs passed. The local Docker daemon/compose-up and production deployment are not available/performed in this environment. See the PHASE 1 section and "Not verified".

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

- Accounts, authentication, registration, profiles, sessions or permissions.
- Uploads, drafts, publishing, Creator Studio, file serving, real 3D files or a working 3D viewer.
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

- `main` and `origin/main` are clean; the implementation commits `b80b8b2`, `673f0a7` and `db08892` are on `main`, with this report as a docs-only follow-up commit on top.
- Commits: `b80b8b2` (localization implementation), `673f0a7` (localized 404/test-count follow-up), `db08892` (CI homepage assertion correction).
- No pull request exists for this work; the user asked for a direct push to `main`.
