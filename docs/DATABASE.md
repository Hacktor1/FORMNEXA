# FORMNEXA — Database schema and migrations (PHASE 0)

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
- All foreign keys defined and enforced by the database (SQLite foreign keys are enabled for local runs; PostgreSQL enforces them natively)
- Default visibility: `public`
- Seed data is validated by looking up each model's category, author and license; a missing reference raises a `RuntimeError` instead of silently skipping the model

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

- **5 authors:** Formnex Labs, Community Contributor, Open Makers, Professional Studio, Proprietary
- **6 categories:** Electronics, Mechanical Engineering, Workshop, Home & Living, Robotics, Tools
- **5 licenses:** CC BY 4.0, CC BY-SA 4.0, CC BY-NC 4.0, CC0 1.0, Custom
- **4 models:** `starter-robot-arm`, `desktop-calculator`, `smart-lock`, `modular-rack`
- `model_files`, `collections` and `collection_models` are empty in the seed (metadata only; no uploads in PHASE 0)

The migration uses explicit IDs and looks up natural keys before inserting, so re-running it on a scratch database does not duplicate seed rows. It uses Python-generated timestamps (not SQL `now()`), which keeps SQLite and PostgreSQL compatible.

## Migration

`app/db/alembic/versions/0001_init.py` — revision `0001_init`, no `down_revision`, creates the seven tables, indexes, constraints and the seed, with a `downgrade` that drops the tables in reverse dependency order.

Run with:

```bash
# local dev (SQLite), from apps/api
cd apps/api
DATABASE_URL=sqlite:///formnexa-dev.db uv run alembic upgrade head

# Docker/Postgres — normally the entrypoint runs it with RUN_MIGRATIONS=true
DATABASE_URL=postgresql+psycopg://formnexa:***@postgres:5432/formnexa \
  uv run alembic upgrade head

# from any working directory (Alembic paths are relative to alembic.ini)
alembic -c apps/api/alembic.ini upgrade head
```

The Docker image runs `alembic upgrade head` before uvicorn when `RUN_MIGRATIONS=true`; this is what makes a fresh PostgreSQL container serve `/api/models` instead of returning 500.

## Verification

- SQLite fresh upgrade: `authors` 5, `categories` 6, `licenses` 5, `models` 4, `model_files` 0, `collections` 0, `collection_models` 0.
- `downgrade` → 0 tables/data; re-`upgrade` → counts again.
- PostgreSQL migration test (`tests/test_migrations.py::test_fresh_postgres_migration`): 1 passed with an empty PostgreSQL database.
- `/api/models` → 200 with the 4 models; `smart-lock` resolves to the `Proprietary` author (the original seed bug).
- `ix_categories_slug` is present and unique; the test reads it via the SQLite `PRAGMA index_list`/table-info path and the PostgreSQL run uses the same migration.

## Notes

- `count` in `/api/models` is the number of rows returned (max 100 by default), not a total. Add pagination/total when the catalogue exceeds 100 rows.
- There is no migration after `0001_init` yet; future PHASE 1/2 changes should add additive migrations and be tested against both SQLite and PostgreSQL.
- The API uses `DATABASE_URL` from the environment; no credentials are hard-coded. `.env` is ignored; `.env.example` contains placeholders only.
