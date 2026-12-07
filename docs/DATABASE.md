# FORMNEXA — Database schema and migrations (PHASE 1.2)

## Entities

| Entity | Table | Columns (all) |
|---|---|---|
| **Author** | `authors` | `id`, `display_name`, `profile_image`, `description`, `created_at`, `updated_at` |
| **Category** | `categories` | `id`, `name`, `slug`, `parent_id`, `created_at`, `updated_at` |
| **License** | `licenses` | `id`, `name`, `commercial_use`, `modification_allowed`, `attribution_required`, `source_url`, `created_at`, `updated_at` |
| **Model** | `models` | `id`, `slug`, `title`, `description`, `category_id`, `author_id`, `license_id`, `thumbnail`, `preview_file`, `visibility`, `created_at`, `updated_at` |
| **ModelFile** | `model_files` | `id`, `model_id`, `filename`, `format`, `size`, `storage_path`, `checksum`, `created_at` |
| **Collection** | `collections` | `id`, `title`, `description`, `thumbnail`, `created_at`, `updated_at` |
| **CollectionModel** | `collection_models` | `collection_id`, `model_id`, `position` |

## Relationships

- **Author — Model:** one-to-many (`models.author_id` → `authors.id`)
- **Category — Model:** one-to-many (`models.category_id` → `categories.id`)
- **License — Model:** one-to-many (`models.license_id` → `licenses.id`)
- **Model — ModelFile:** one-to-many (`model_files.model_id` → `models.id`, `ON DELETE CASCADE`)
- **Collection — Model:** many-to-many (`collection_models` join table)
- **Category — Category:** self-referential (`parent_id` → `categories.id`)

## Constraints

- `models.slug` unique
- `categories.slug` unique through the `ix_categories_slug` index
- All foreign keys defined and enforced by the database (SQLite foreign keys are
  enabled for local runs; PostgreSQL enforces them natively)
- Default visibility: `public`
- Seed data is validated by looking up each model's category, author and
  license; a missing reference raises a `RuntimeError` instead of silently
  skipping the model

## Indexes

| Table | Columns |
|---|---|
| `authors` | `display_name` (lookup by natural key in the seed) |
| `categories` | `id`, `name`, `slug` (`ix_categories_slug` unique) |
| `licenses` | `id` |
| `models` | `id`, `slug`, `title`, `visibility` |
| `model_files` | `id`, `model_id`, `checksum`, `format` |
| `collections` | `id`, `title` |
| `collection_models` | `collection_id`, `model_id` |

## Seed data

- **5 authors:** Formnex Labs, Community Contributor, Open Makers, Professional
  Studio, Proprietary
- **6 categories:** Electronics, Mechanical Engineering, Workshop, Home &
  Living, Robotics, Tools
- **5 licenses:** CC BY 4.0, CC BY-SA 4.0, CC BY-NC 4.0, CC0 1.0, Custom
- **4 models:** `starter-robot-arm`, `desktop-calculator`, `smart-lock`,
  `modular-rack`
- `model_files`, `collections` and `collection_models` are empty in the seed
  (metadata only; no uploads in this phase)

The migration uses explicit IDs and looks up natural keys before inserting, so
re-running it on a scratch database does not duplicate seed rows. It uses
Python-generated timestamps (not SQL `now()`), which keeps SQLite and PostgreSQL
compatible.

## Migration

`app/db/alembic/versions/0001_init.py` — revision `0001_init`, no
`down_revision`, creates the seven tables, indexes, constraints and the seed,
with a `downgrade` that drops the tables in reverse dependency order.

Run with:

```bash
# local dev (SQLite), from apps/api
cd apps/api
DATABASE_URL=sqlite:///formnexa-dev.db uv run alembic upgrade head

# Docker/Postgres — normally the entrypoint runs it with RUN_MIGRATIONS=true
DATABASE_URL=postgresql+psycopg://formnexa:${POSTGRES_PASSWORD}@postgres:5432/formnexa \
  uv run alembic upgrade head

# from any working directory (Alembic paths are relative to alembic.ini)
alembic -c apps/api/alembic.ini upgrade head
```

The Docker image runs `alembic upgrade head` before uvicorn when
`RUN_MIGRATIONS=true`; this is what makes a fresh PostgreSQL container serve
`/api/models` instead of returning 500.

## API/DB notes for PHASE 1.2

- `GET /api/models` returns `total` (the number of matches) and `count` (the rows
  in the page), plus `limit` and `offset`; `limit` is 1–500 (default 100) and
  `offset` is ≥ 0. Ordering is deterministic by model id ascending.
- `GET /api/models/{slug}` returns file metadata only: `filename`, `format`,
  `size`, `created_at`. `model_files.storage_path` and `checksum` are internal
  and are not serialized, so no server path leaks through the API.
- `models.preview_file` may point at a 3D asset, but there is no public
  file-serving route yet. `preview3d.url` is therefore `null` in the API and the
  UI shows a placeholder; no guessed URL is produced. When uploads/serve exist,
  this is the field the safe serving route will populate.
- There is no migration after `0001_init` yet; future PHASE 1/2 changes should add
  additive migrations and be tested against both SQLite and PostgreSQL.

## Verification

- SQLite fresh upgrade: `authors` 5, `categories` 6, `licenses` 5, `models` 4,
  `model_files` 0, `collections` 0, `collection_models` 0.
- `downgrade` → 0 tables/data; re-`upgrade` → counts again.
- PostgreSQL 17 migration test
  (`tests/test_migrations.py::test_fresh_postgres_migration`): **1 passed** with a
  fresh PostgreSQL database (also run against the local `postgres:17-alpine`
  container).
- `/api/models` → 200 with the 4 models; `/api/models?limit=2&offset=2` →
  `count=2`, `total=4`, slugs `smart-lock`, `modular-rack`; unknown slug → 404;
  `limit=0` → 422.
- Full backend suite: **57 passed, 1 skipped** (58 collected) on SQLite.

## Notes

- `count` is the number of rows returned (page size), not a total; `total` is the
  full match count. Pagination is implemented on the API and `/explore`.
- The API uses `DATABASE_URL` from the environment; no credentials are hard-coded.
  `.env` is ignored; `.env.example` contains placeholders only.