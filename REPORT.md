# FORMNEXA – PHASE 0 – Project Foundation

**Status:** ✅ Complete (PHASE 0 foundation)

---

## 1. What was created

A clean, production-ready baseline for the **3D Model Discovery Platform**,
built in complete isolation from the existing NEXUS services.

### Repository layout

```
formnexa/
├── apps/
│   ├── web/              # Next.js 16 + React 19 + TypeScript + Tailwind CSS
│   │   ├── app/          # layout.tsx, page.tsx
│   │   ├── components/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── lib/
│   │   └── public/
│   └── api/              # FastAPI 0.165.0 backend
│       ├── app/
│       │   ├── api/      # /api router group, /healthz, /api/models
│       │   ├── core/     # pydantic-settings config + request-id/CORS middleware
│       │   └── db/       # sync engine, get_db, 7 ORM models
│       └── tests/        # (PHASE 3+)
├── packages/             # shared/ + ui/ (future)
├── infrastructure/
│   └── docker/           # docker-compose.yml + Dockerfile.api
├── docs/
│   ├── ARCHITECTURE.md
│   ├── VISION.md
│   ├── DATABASE.md
│   ├── API.md
│   ├── DESIGN_SYSTEM.md
│   ├── SECURITY.md
│   └── ROADMAP.md
├── alembic.ini
├── pyproject.toml        # uv.lock bundle for deps
├── requirements.lock.txt
├── .env.example
└── .gitignore
```

### Technology stack (exact versions)

| Layer | Version |
|---|---|
| Next.js / React / TS | `16.4.6` / `19.3.1` / `7.0.2` |
| Tailwind CSS / ESLint / Prettier | `4.3.5` / `10.16.0` / `3.10.1` |
| FastAPI / uvicorn | `0.165.0` / `0.55.0` |
| SQLAlchemy / Alembic | `2.1.9` / `1.20.1` |
| psycopg / Pydantic / pydantic-settings | `3.3.9` / `2.14.4` / `2.16.3` |
| Python / uv / npm / Node | `3.11.17` / `0.12.23` / `11.19.1` / `26.8.2` |

---

## 2. Files changed / added

### Added

| File | Purpose |
|---|---|
| `apps/web/app/layout.tsx` | Next.js root layout (HTML shell) |
| `apps/web/app/page.tsx` | Homepage (placeholder) |
| `apps/api/pyproject.toml` | Backend dependencies (pinned) |
| `apps/api/app/main.py` | FastAPI app factory, routes (`/healthz`, `/api/models`) |
| `apps/api/app/core/config.py` | Settings (pydantic-settings) |
| `apps/api/app/core/health.py` | Health endpoint |
| `apps/api/app/core/middleware.py` | CORS, request timeout, request-id |
| `apps/api/app/db/session.py` | SQLAlchemy sync engine + `get_db` |
| `apps/api/app/api/__init__.py` | `/api` router group (prefix `/api`) |
| `apps/api/app/api/health.py` | `GET /healthz` (DB round-trip) |
| `apps/api/app/api/models.py` | `GET /api/models` (model listing) |
| `apps/api/app/db/models.py` | 7 ORM models (Model, ModelFile, Category, Author, License, Collection, CollectionModel) |
| `apps/api/app/db/alembic/versions/0001_init.py` | Initial migration (tables + seed) |
| `apps/api/app/db/alembic/env.py` | Alembic env (sync, absolute path) |
| `apps/api/alembic.ini` | Alembic config (absolute path) |
| `apps/web/package.json` / `package-lock.json` | Next.js front-end |
| `apps/api/.gitignore` | API ignore (venv, db, pycache) |
| `docs/ARCHITECTURE.md`, `VISION.md`, `DATABASE.md` | Documentation |
| `README.md` | Project README |
| `REPORT.md` | PHASE 0 report |
| `.gitignore` (updated) | Added local DB, venv, node_modules, alembic pycache |

### Modified

| File | Change |
|---|---|
| `apps/api/main.py` | App factory `create_app()`; `/healthz` at root, `/api/models` in `/api` group |
| `apps/api/app/api/__init__.py` | `/api` group only (models) |
| `apps/api/alembic.ini` | Absolute path (works outside CWD) |
| `apps/api/app/db/alembic/versions/0001_init.py` | SQLite-compatible (inline FK), idempotent seed |
| `apps/api/.gitignore` | Added `formnexa-dev.db`, `patch_seeds.py` |

---

## 3. Database & migration

- **Engine:** synchronous `create_engine` (SQLite file local-dev / Postgres via docker compose)
- **ORM models:** Model, ModelFile, Category, Author, License, Collection, CollectionModel — with FK constraints and indexes.
- **Alembic:** `alembic upgrade head` applied successfully (the `formnexa-dev.db` SQLite file contains all tables + seed data: 4 authors, 6 categories, 5 licenses, 3 starter models).

---

## 4. Test results

| Test | Result |
|---|---|
| Backend Python import (`from app.main import app`) | ✅ PASS |
| `GET /healthz` | ✅ **200** `{"database":"reachable",...}` |
| `GET /api/models` | ✅ **200** `{"count":3,"models":[...]}` |
| Backend deps (`.venv/bin/pip install -r requirements.txt`) | ✅ PASS (8 packages) |
| `npm run build` (frontend) | ✅ **Compiled successfully** (TS check passed) |
| `npm install --no-audit --no-fund` | ✅ PASS (129 packages) |

---

## 5. Known issues / blockers

| # | Issue | Status |
|---|---|---|
| 1 | `psycopg[binary,async]` fails to import under SQLAlchemy 2.1.9 | Fixed → sync `psycopg[binary]` + sync engine |
| 2 | SQLite needs `datetime('now')` as a raw SQL string | Fixed |
| 3 | Alembic `prepend_sys_path` is CWD-relative | Absolute path in `alembic.ini` |
| 4 | `op.execute()` doesn't accept dict params in Alembic 1.20 | Seed INSERTs use sync session |
| 5 | Docker socket is root:docker (660); non-root can't start containers | Documented — Postgres runs via `docker compose` only when in `docker` group |
| 6 | No Postgres server installed locally | API uses SQLite file for local dev; Docker Postgres is the shipped default |

---

## 6. What's left

- PHASE 1: Design System (colors, typography, navigation, buttons, cards, inputs, badges, responsive layout)
- PHASE 2: Homepage (search bar, featured models, trending, categories, collections)
- PHASE 3: Model Library (Explore, Search, filters, sorting, pagination)
- PHASE 4: 3D Preview (GLB/GLTF viewer, Three.js, model-thumbnails)
- PHASE 5: Stabilization (security hardening, accessibility, E2E, performance)

---

## 7. Next step

**PHASE 1 – Design System.** This is the natural next step after the verified foundation.
