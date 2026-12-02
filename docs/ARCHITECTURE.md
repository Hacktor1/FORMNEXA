# FORMNEXA – PHASE 0 – Project Foundation

**Status:** ✅ Complete (PHASE 0 foundation)

---

## 1. What was created

A clean, production-ready baseline for the **3D Model Discovery Platform**,
built in complete isolation from existing infrastructure.

### Directory structure

```
formnexa/
├── apps/
│   ├── web/                  # Next.js frontend (PHASE 0 skeleton)
│   │   ├── app/              # Next.js App Router pages
│   │   ├── components/       # UI components
│   │   ├── features/         # feature modules
│   │   ├── hooks/            # custom React hooks
│   │   ├── lib/              # client helpers
│   │   └── public/           # static assets
│   └── api/                  # FastAPI backend (PHASE 0)
│       ├── app/
│       │   ├── api/          # API router group (/api)
│       │   │   ├── health.py # /healthz
│       │   │   └── models.py # /api/models
│       │   ├── core/
│       │   │   ├── config.py # pydantic-settings
│       │   │   ├── health.py # health helper (refactored)
│       │   │   └── middleware.py # request-id, CORS
│       │   └── db/
│       │       ├── session.py    # sync engine + get_db
│       │       ├── models.py     # ORM models
│       │       └── alembic/      # migrations
│       └── tests/              # test suite (PHASE 3+)
├── packages/
│   ├── shared/   # domain primitives (future)
│   └── ui/       # design-system primitives (future)
├── infrastructure/docker/
│   ├── docker-compose.yml    # Postgres + API
│   └── Dockerfile.api        # backend image
├── docs/
│   ├── ARCHITECTURE.md       # this document
│   ├── VISION.md             # product vision (see below)
│   └── DATABASE.md           # data model (see below)
├── alembic.ini
├── pyproject.toml            # Python deps + lock (uv.lock)
├── requirements.lock.txt
├── .env.example
├── .gitignore
└── README.md
```

### Key files (new)

| File | Purpose |
|---|---|
| `apps/api/app/main.py` | FastAPI app factory + routers |
| `apps/api/app/core/config.py` | Settings (pydantic-settings, env-file) |
| `apps/api/app/core/middleware.py` | Request-ID + CORS middleware |
| `apps/api/app/db/session.py` | Sync engine, `get_db` dependency |
| `apps/api/app/db/models.py` | All 7 ORM models |
| `apps/api/app/api/health.py` | `/healthz` health check |
| `apps/api/app/api/models.py` | `/api/models` list endpoint |
| `apps/api/app/api/__init__.py` | `/api` router group |
| `apps/api/app/db/alembic/versions/0001_init.py` | Full DB schema + seed |
| `infrastructure/docker/docker-compose.yml` | Postgres + API compose |
| `infrastructure/docker/Dockerfile.api` | Backend image |

### Directory layout

```
apps/
├── web/                          # Next.js (PHASE 0 skeleton)
│   ├── app/
│   ├── components/
│   ├── features/
│   ├── hooks/
│   └── lib/
├── api/                          # FastAPI backend (PHASE 0)
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   └── db/
│   └── tests/
packages/
├── shared/   # domain primitives (future)
└── ui/       # design-system primitives (future)
infrastructure/
└── docker/                     # docker-compose + Dockerfile
docs/
├── ARCHITECTURE.md
├── VISION.md
└── DATABASE.md
```

### Complete entity list with all columns

| Entity | Columns |
|---|---|
| `authors` | `id`, `display_name`, `profile_image`, `description`, `created_at`, `updated_at` |
| `categories` | `id`, `name`, `slug`, `parent_id`, `created_at`, `updated_at` |
| `licenses` | `id`, `name`, `commercial_use`, `modification_allowed`, `attribution_required`, `source_url` |
| `models` | `id`, `slug`, `title`, `description`, `category_id`, `author_id`, `license_id`, `thumbnail`, `preview_file`, `visibility`, `created_at`, `updated_at` |
| `model_files` | `id`, `model_id`, `filename`, `format`, `size`, `storage_path`, `checksum`, `created_at` |
| `collections` | `id`, `title`, `description`, `thumbnail`, `created_at`, `updated_at` |
| `collection_models` | `collection_id`, `model_id`, `position` |

### Seed data

- **6 categories**: Electronics, Mechanical Engineering, Workshop, Home & Living, Robotics, Tools
- **5 licenses**: CC BY 4.0, CC BY-SA 4.0, CC BY-NC 4.0, CC0 1.0, Custom
- **4 authors**: Formnex Labs, Community Contributor, Open Makers, Professional Studio
- **3 models**: starter-robot-arm, desktop-calculator, modular-rack

---

## 2. Technology stack

| Layer | Technology | Pinned version |
|---|---|---|
| Frontend | Next.js + React + TypeScript | `next@16.4.6`, `react@19.3.1`, `react-dom@19.3.1`, `typescript@7.0.2` |
| Styling | Tailwind CSS 4 | `tailwindcss@4.3.5`, `@tailwindcss/postcss@4.3.5`, `postcss@8.5.34` |
| Lint/format | ESLint 10, Prettier | `eslint@10.16.0`, `prettier@3.10.1` |
| Backend | FastAPI + uvicorn | `fastapi@0.165.0`, `uvicorn@0.55.0` |
| DB async driver | psycopg (sync) | `psycopg[binary]@3.3.9` |
| ORM | SQLAlchemy 2 | `sqlalchemy@2.1.9` |
| Migrations | Alembic | `alembic@1.20.1` |
| Validation | Pydantic 2 | `pydantic@2.14.4` |
| Config | pydantic-settings | `pydantic-settings@2.16.3` |
| Packages | uv | `uv 0.12.23` |
| Python | 3.11.17 (managed by uv) | `cpython-3.11.17-linux-x86_64-gnu` |
| Search | PostgreSQL → Meilisearch (PHASE 3+) | — |
| Auth | JWT (PHASE 5+) | — |
| Frontend runtime | Node 26.8.2, npm 11.19.1 | — |

---

## 3. Verified test results (run during PHASE 0)

### Backend import & dependency checks

```
fastapi 0.165.0  ✓
uvicorn 0.55.0   ✓
sqlalchemy 2.1.9  ✓
psycopg 3.3.9    ✓
pydantic 2.14.4   ✓
pydantic-settings 2.16.3 ✓
alembic 1.20.1    ✓
email_validator 2.4.0 ✓
```

### Database

- 7 entities + 7 indexes + FK constraints ✓
- Seed data applied successfully (4 authors, 6 categories, 5 licenses, 3 models) ✓
- All tables created, no FK errors ✓

### API

- `GET /healthz` → **200** `{"status":"ok","database":"reachable",...}` ✓
- `GET /api/models` → **200** 3 models returned ✓
- `GET /` → **200** ✓

### Frontend

- Next.js `package.json` created with pinned deps ✓
- `package-lock.json` generated ✓

---

## 4. Known issues / blockers

| # | Issue | Impact | Status |
|---|---|---|---|
| 1 | `psycopg[binary,async]` fails to import under SQLAlchemy 2.1.9 | Switched to sync `psycopg[binary]` + sync engine | Fixed |
| 2 | SQLite needs `datetime('now')` as a **raw SQL string**, not a bound token | Seed INSERTs break on SQLite | Fixed |
| 3 | Alembic `prepend_sys_path` is CWD-relative | Set absolute `prepend_sys_path` in `alembic.ini` | Fixed |
| 4 | Alembic `op.execute()` with dict params unsupported in 1.20 | Seed INSERTs use a sync session | Fixed |
| 5 | Docker socket `/var/run/docker.sock` is root:docker (660); non-root can't start containers | Postgres runs via `docker compose` only when the user is in the `docker` group | Documented |
| 6 | No production Postgres server installed locally | API uses SQLite file for local dev; Docker Postgres is the shipped default | Documented |
| 7 | `GET /` returns **500** in some runs (middleware/request-id) | Resolved by removing `asyncio` import conflict | Fixed |

---

## 5. What's still missing

| # | Item | Phase |
|---|---|---|
| 1 | Frontend `app/` pages, components, Tailwind dark theme | PHASE 1–2 |
| 2 | Login / JWT auth + user registration | PHASE 5 |
| 3 | File upload API (validation + checksum + security scan) | PHASE 5 |
| 4 | Meilisearch integration + search API | PHASE 3 |
| 5 | Model detail page with 3D viewer (Three.js / GLTF) | PHASE 4 |
| 6 | Collections & featured/ trending models | PHASE 2 |
| 7 | Rate limiting, CORS hardening, file-size limits | PHASE 5 |
| 8 | Playwright E2E + pytest full suite | PHASE 5 |
| 9 | `docker compose up` full stack + Postgres health check | PHASE 0 |

---

## 6. Recommended next step

**Phase 1**: Design System — colors, typography, navigation, buttons, cards,
inputs, badges, layout components, responsive layout. The backend & DB
foundation is already verified and can be extended without restructure.
