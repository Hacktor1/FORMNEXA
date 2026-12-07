# FORMNEXA — Roadmap

Status legend: ✅ implemented and verified · 🟧 planned (not implemented) · ⬜ later / long-term.

## Implemented

- ✅ **PHASE 0 — foundation:** FastAPI API, Next.js App Router, PostgreSQL/SQLite,
  Alembic migrations, seed data, production configuration guard, Docker/compose.
- ✅ **PHASE 1 — library:** design system, homepage, Explore with search/category
  filters and pagination, model cards.
- ✅ **PHASE 1.2 — detail, 3D slot, pagination:** `/models/[slug]` detail page and
  API endpoint, 404/error handling, file metadata (no storage paths or checksums
  exposed), a 3D preview component for GLB/GLTF (lazy; placeholder while no files
  exist), API pagination with `total`, Explore pagination preserving `q`/`category`,
  and the product/architecture/database docs.
- ✅ **PHASE 1.2.1 — audit hardening:** public API list/detail filtered to
  `visibility="public"` (non-public slug → 404, `total`/pagination public-only),
  model detail 404 vs. connection/API error flow, 3D `load`/`error` listener
  lifecycle, corrected search metadata (slug/title/description + category) and
  regression tests. Accounts, uploads and creator publishing remain planned.

## Next: user accounts and authentication (🟧 not implemented)

- Registration, login and logout.
- Secure password storage (hashing, never plaintext), input validation, rate
  limiting and account protection.
- Session/token expiry and secure cookies (or a reviewed token strategy), CSRF
  protection for cookie-based sessions.
- Protected private API endpoints and authorization checks.
- A user profile and linking the account to an author/creator.
- Audit/observability for authentication events.

Design constraints: never store plaintext passwords; use a vetted hashing
algorithm; keep secrets out of the repo; choose server-side sessions or httpOnly
cookies deliberately; expire sessions; validate and rate-limit login/registration.

## Next: community publishing (🟧 not implemented — one of the most important parts)

Data model and API design:

- owner (user), draft vs published state, timestamps, visibility;
- create, edit and delete own content; authorization so users can only modify or
  delete their own content or content explicitly granted to them;
- uploads: images/previews and 3D files; GLB/GLTF first, other formats only if
  safely supported;
- file security: allowed MIME types plus content sniffing, size limits, per-user
  and storage quotas, malware scanning/quarantine, storage outside public server
  paths, signed URLs when serving;
- licenses, categories and tags;
- API: draft CRUD, publish/unpublish, upload, file listing and delete, with
  validation and explicit error contracts;
- UI: Creator Studio, upload flow, draft/publish states and an own dashboard.

## Later / long-term (⬜)

- AI design assistant, CAD editor, slicing/print pipeline, printer connection,
  manufacturing network and payments/orders.
- i18n (English and others), accessibility/performance audits and a real 3D
  preview once files exist.

## Explicitly not in this phase

Registration/login, uploads, full creator profiles, AI generation, CAD editor,
slicer, printer connection, manufacturing network and payments/orders are future
stages. Only the plan and the foundations are updated here.

## Language

Czech is the default user-facing language. New UI text is Czech; internal
code/API names stay English. A full language switcher is not required yet; the
architecture keeps translation strings separate so English and other languages
can be added later.