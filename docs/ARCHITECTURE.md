# FORMNEXA — Architecture (PHASE 0 + PHASE 1 + PHASE 1.2)

**Status:** PHASE 0 foundation, PHASE 1 library delivery and PHASE 1.2 model
detail / 3D slot / pagination are implemented. Accounts, uploads and creator
publishing are planned only (see `docs/ROADMAP.md`).

## 1. Overview

FastAPI API + Next.js App Router front end, PostgreSQL 17 in Docker / SQLite
locally, and Alembic migrations. The home page, `/explore` and the model detail
page are server components; search is a native GET form, so it works without
client-side JavaScript. The API exposes `/healthz` and the `/api/models` catalogue
(list + detail).

## 2. Directory structure

```text
formnexa/
├── apps/
│   ├── api/
│   │   ├── app/
│   │   │   ├── api/             # health.py, models.py (list + detail), router group
│   │   │   ├── core/            # config.py, middleware.py
│   │   │   └── db/              # session.py, models.py, alembic/
│   │   ├── tests/               # test files + conftest.py
│   │   ├── alembic.ini
│   │   └── pyproject.toml
│   └── web/
│       ├── app/
│       │   ├── page.tsx              # home: hero + featured models (limit 12)
│       │   ├── explore/page.tsx      # dynamic filtered, paginated results
│       │   ├── models/[slug]/
│       │   │   ├── page.tsx          # model detail (server component)
│       │   │   ├── loading.tsx       # detail skeleton
│       │   │   └── not-found.tsx     # shared model-not-found UI
│       │   ├── 404/page.tsx          # 404 page used by the middleware guard
│       │   └── layout.tsx / globals.css
│       ├── components/
│       │   ├── cards/model-card.tsx
│       │   ├── pagination/pagination.tsx
│       │   ├── viewers/model-3d-block.tsx
│       │   ├── viewers/model-3d-preview.tsx
│       │   ├── not-found/model-not-found.tsx
│       │   └── ui/ ...
│       ├── lib/
│       │   ├── api.ts                # server-only API client + types
│       │   ├── explore-href.ts       # URL builder preserving q/category/page
│       │   ├── count.ts / format.ts
│       │   └── ...
│       ├── middleware.ts             # /models/:slug 404 status guard
│       ├── next.config.ts / package.json / tsconfig.json
│       └── ...
├── infrastructure/docker/
│   ├── Dockerfile.api
│   ├── entrypoint.sh
│   └── docker-compose.yml
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── ROADMAP.md
│   ├── SECURITY.md
│   ├── AUDIT_FIX_REPORT.md
│   └── DESIGN_SYSTEM.md
├── .github/workflows/ci.yml
├── requirements.lock.txt
├── uv.lock
└── README.md / REPORT.md
```

## 3. Runtime and data flow

1. Browser requests `/`, `/explore` or `/models/[slug]`.
2. The Next server components fetch the API server-side with `API_BASE_URL` from
   the runtime environment. It is not a `NEXT_PUBLIC_*` variable, so the API URL
   is not embedded in client JavaScript and can be changed without a rebuild.
3. `GET /api/models?q=&category=&limit=&offset=` validates the input, queries
   SQLAlchemy and returns `count` (rows in this page), `total` (public matches),
   `limit`, `offset`, `query`, `category` and `models` (public models only).
   Ordering is deterministic by model id ascending. Invalid `limit` (1–500) or
   negative `offset` → 422.
4. `GET /api/models/{slug}` returns one public model with its metadata, a `files`
   array (filename, format, size, created_at — no `storage_path` or `checksum`)
   and `preview3d` (`supported_formats`, `format`, `url`). `url` is `null` until
   a safe file-serving route exists; no fake asset is invented. A non-public or
   unknown slug → 404, so existence is not disclosed.
5. `/explore` reads `page` (default 1; invalid values fall back to 1), sends
   `limit=12` and `offset=(page-1)*12`, computes `pages = ceil(total/limit)`,
   preserves `q`/`category` in every pagination link, and shows an out-of-range
   page ("Strana neexistuje") with a link to the last page. `/` uses
   `limit=12` for the hero/featured preview.
6. `/models/[slug]` calls the API detail endpoint. A 404 calls `notFound()` and
   renders the shared 404 UI; other API errors render an `ErrorState` with a
   retry link. A middleware pre-check on `/models/:slug` rewrites a missing model
   to `/404` with HTTP 404, so crawlers get the real status even though this
   Next build renders the route-segment not-found with a 200. If the API is
   unreachable, the middleware passes through and the page shows its error state.
7. On a fresh container, the entrypoint runs `alembic upgrade head` when
   `RUN_MIGRATIONS=true`, then starts uvicorn with 4 workers as `appuser`.

## 4. API

| Method | Path | Behavior |
|---|---|---|
| GET | `/healthz` | Status/service/environment, database reachability, request id, response time |
| GET | `/api/models` | `q` (slug/title/description, max 200), `category` (slug), `limit` (1–500, default 100), `offset` (≥0); response `count`, `total`, `limit`, `offset`, `query`, `category`, `models`. `total` is the number of matches; `count` is the page size. Invalid limit/offset → 422. |
| GET | `/api/models/{slug}` | Public detail: metadata, `files` metadata, `preview3d` (`supported_formats`, `format`, `url`); 404 when missing or non-public. |

The API is a read-only catalogue in this phase: no writes, uploads or
authentication.

## 5. Data layer

Seven entities: authors, categories, licenses, models, model_files, collections,
collection_models. The full schema and seed are in [`DATABASE.md`](DATABASE.md).
Migration `0001_init` creates the tables, the unique `ix_categories_slug` index,
the 5-author / 6-category / 5-license / 4-model seed and a `downgrade`.
`model_files` is empty in the seed; `models.preview_file` may be set, but there
is no public file route yet, so `preview3d.url` stays `null` rather than pointing
at a guessed path.

## 6. Docker / deployment

- Single-stage `Dockerfile.api` (no build stage); non-root `appuser`;
  `ENTRYPOINT ["/usr/local/bin/formnexa-entrypoint"]`; `RUN_MIGRATIONS`;
  uvicorn `--workers 4`; `/healthz` healthcheck.
- `docker-compose.yml`: PostgreSQL 17-alpine, healthcheck,
  `depends_on: service_healthy`, required `SECRET_KEY`/`POSTGRES_PASSWORD` (`:?`),
  API published on `127.0.0.1:8000`.
- Verified with Podman (build/run/health/data) because the local Docker daemon is
  not usable; compose config was validated with `docker compose config`.
- The image does not contain a production secret; `.env` is ignored.

## 7. Frontend

- `app/page.tsx`: server component with a native `<form action="/explore" method="get">`;
  `limit=12`, real hero/featured models and real counts/total; no fake data.
- `app/explore/page.tsx`: `force-dynamic`, `q`/`category`/`page`, `limit=12`,
  `offset`, `total`/`pages`, the pagination component, and empty/error/out-of-range
  states; filters are preserved in the URL.
- `app/models/[slug]/page.tsx`: server component using `fetchModel`; a 404
  calls `notFound()`, any other API failure (network/5xx) sets `hasError` and
  renders `ErrorState`, and a successful load renders the detail. It also renders
  media, `Model3DBlock`, a files table
  (`formatBytes`), license terms, metadata and a back link; `loading.tsx` skeleton;
  `not-found.tsx` shared with `app/404/page.tsx`.
- `components/viewers/model-3d-block.tsx` and `model-3d-preview.tsx`:
  `next/dynamic` with `ssr:false`, `@google/model-viewer` for GLB/GLTF,
  `orbit="0deg 75deg 105%"`, auto-rotate, loading/error with retry; the viewer is
  mounted only when the block is opened and `preview3d.url` is present.
  `load`/`error` listeners are registered in a layout effect (before any
  asynchronous load can complete) and removed on unmount. No fake asset is
  generated; the demo has no real GLB/GLTF file, so a real-file runtime check is
  still outstanding.
- `components/pagination/pagination.tsx`: previous/next, a window of pages
  (max 7, ellipses, `aria-current="page"`), Czech labels.
- `middleware.ts`: for `/models/:slug` it checks the API and rewrites missing
  models to `/404` with status 404; API failures pass through.
- `lib/api.ts`: server-only API client and types (`ModelDetail`,
  `ModelFileData`, `Model3DPreview`, `ModelsResponse`); no storage paths.
- Tailwind 4 with `postcss.config.mjs`, imported `globals.css`, no Google Fonts;
  flat ESLint; TypeScript strict.

## 8. 3D preview approach

- `@google/model-viewer` (a custom element) rather than three.js/react-three-fiber:
  GLB/GLTF first, browser-native rendering, no extra React scene stack.
- Lazy client component (`ssr:false`) so the page does not load the viewer until
  needed; poster from the thumbnail; orbit `0deg 75deg 105°`; min/max camera orbit
  auto; auto-rotate; loading/error states with retry.
- No upload and no invented URLs: `preview3d.url` comes only from
  `Model.preview_file` and is `null` while no safe file-serving route exists; the
  UI shows a placeholder and states that the public URL will be added in a later
  stage. The data interface is ready for real files.
- Later: serve files from a controlled endpoint with size/type checks and
  authorization when uploads exist (see `ROADMAP.md`).

## 9. CI and verification

`.github/workflows/ci.yml` has backend (SQLite + PostgreSQL migration), frontend
(`npm ci`, lint, typecheck, build, homepage checks) and Docker (image build,
PostgreSQL 17, health, models) jobs. Dummy values only; `permissions: contents: read`.

Local results: backend **57 passed, 1 skipped** (58 collected) on SQLite;
PostgreSQL 17 migration **1 passed** with a fresh database; frontend **vitest 5
passed**, lint/typecheck/build 0; runtime checks: API pagination/detail/404/422,
web homepage/Explore `?q=robot`/page-2-out-of-bounds/detail/404 (real 404 status
and copy), homepage and Explore only real seed data. GitHub Actions: the run for
the PHASE 1.2 code commit is recorded in `REPORT.md`.

Note: Next 16.4.6 prints a deprecation notice that `middleware.ts` is renamed to
`proxy.ts` in a future major. The current file is verified working; the rename is
a follow-up cleanup, not a functional gap.

## 10. Known limitations

- No auth, uploads, creator profiles or publishing: the catalogue is read-only.
  These are planned, not implemented.
- No 3D files in the seed → the preview is a prepared placeholder, not a broken
  viewer.
- The middleware adds one API check per model page (correctness of the 404
  status); it passes through when the API is unavailable.
- `count` is the page size; `total` is the full match count; pagination is
  implemented on the list API and `/explore`.
- Migrations run in every API replica; for scale, use a separate one-shot job.
- Next 16.4.6 middleware deprecation notice (future `proxy.ts`).
- TypeScript 7.0.2 → 6.0.3 is a dev-tooling downgrade for `typescript-eslint`
  8.74.
- `model_files`, `collections` and `collection_models` are empty in the seed.

## 11. What's next

Follow `docs/ROADMAP.md`: accounts/authentication, then community publishing
(data model/API, uploads, authorization, safe storage), then Creator Studio and
real 3D files. Later: AI design assistant, CAD editor, slicing/print pipeline,
manufacturing network and payments.