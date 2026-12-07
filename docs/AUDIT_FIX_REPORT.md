# FORMNEXA — PHASE 0 — Report oprav a technického auditu

**Datum:** 2026-12-07
**Předmět:** oprava současného FORNINEXA projektu podle technického auditu.
**Omezení:** žádná nová homepage ani nové produktové funkce; PHASE 1 nebyla zahájena. Cílem je stabilita, přenositelnost, bezpečnost a ověřitelná funkčnost.
**Prostředí:** Podman 6.2.1, PostgreSQL 17-alpine, `pgserver` PostgreSQL 16.2, SQLite, Python 3.11.17 v `apps/api/.venv`, Node 26.13.1 (lokálně) / Node 22 (CI), npm 11.20.0, uv 0.13.13.

## 1. Shrnutí

Projekt prošel technickým auditem. Hlavní překážky byly v spouštění a migracích (Docker/entrypoint, cesta k Alembici, neexistující balíček v locku), v bezpečnostních defaultech (produkční hodnoty, CORS, `.env`) a v frontendu (nahrazení stránky, filtry, Tailwind 4, ESLint, TS). Změny jsou v pracovním stromě a budou odeslány na GitHub; zákres PHASE 0 je pokrytý, neověřené části jsou výslovně uvedeny v sekci 4.

| Oblast | Původní stav | Oprava | Ověřeno |
| --- | --- | --- | --- |
| Docker/backend | Gunicorn chyběl, entrypoint nebyl použit, migrace nespouštěly se při startu | `entrypoint.sh` + `RUN_MIGRATIONS`, uvicorn 4 workers, non-root, healthcheck | Image build/run/health/data, restart idempotentní, negativní testy exit 1 |
| Alembic | absolutní cesty/CWD, chybějící `settings` | relativní `%(here)s`, `sys.path`, `DATABASE_URL`, escapování | cesta z `/tmp`, upgrade/downgrade/reupgrade, PostgreSQL |
| Závislosti | neexistující `uvicorn-standard` v locku | odebrán, 18 balíčků, `uv lock` | čistý venv, testy |
| Migrace/seed | chyběl autor `Proprietary`, dokumentace nesedela | `0001_init` s 5 autory, 6 kategoriemi, 5 licencemi, 4 modely, unikátní index `ix_categories_slug`, `downgrade` | SQLite i PostgreSQL, counts 5/6/5/4/0/0/0 |
| Bezpečnost | produkční placeholdery, default DB heslo, CORS `*` | guardy v `config.py`, CORS allow-list, `.env.example` bez reálných hodnot, `.env` ignorován | 5 negativních kontejnerových testů exit 1, CORS allow/deny |
| Frontend | client page, `onSubmit`, smyšlené počty, chybějící `/explore`, chyby češtiny, `next/font/google` | server component, native GET formulář, `/explore`, API + stavy chyby/prázdno, texty, systémový font | HTTP 200, filtry, prázdný stav, API down/up, bez Google Fonts, CSS |
| Tailwind/ESLint/TS | chyběl postcss config, `globals.css` neimportován, neplatný selektor, bez ESLint flat config | postcss, import, `:«redacted:secret-source»`, `eslint.config.mjs`, TypeScript 6.0.3 | lint 0, typecheck 0, build 0, CSS 20 353 B |
| Testy/CI | chyběly testy a CI; `uv run pytest` padal na importu `app` | 5 testovacích souborů + nové bezpečnostní testy, `pythonpath`, workflow 3 jobs | 29 passed + 1 skipped (30), PostgreSQL 17 test 1 passed; finální run 47881621814 (commit `5ed4288`) prošel; předchozí run 47867928706 (`ef178f2`) prošel pro CI fix |
| Dokumentace | staré čísla/stratigrafie, chyběla `SECURITY.md` | `README.md`, `REPORT.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, nový `docs/SECURITY.md`, tento report | dokumentace odpovídá kódu |

> Poznámka: sekce 2 zachovává historické nálezy a ověření z předchozího auditu; finální stav, final run 47881621814 a aktuální testy jsou v sekcích 2.10, 3 a 6.

## 2. Findings

### 2.1 Docker: entrypoint nespouštěl migrace

- **Původní stav:** `infrastructure/docker/Dockerfile.api` spouštěl uvicorn, ale neměl `ENTRYPOINT`; `entrypoint.sh` existoval, ale nebyl použit. `/healthz` selhalo `SELECT 1` a vraťo 200 i na prázdné databázi; `/api/models` bylo 500. Existující migrace se při startu nespouštěly.
- **Příčina:** healthcheck se nespouštěl nad migracemi a Dockerfile neměl entrypoint.
- **Oprava:** `entrypoint.sh` s `RUN_MIGRATIONS=true` spustí `alembic upgrade head`, pak `exec "$@"`. `Dockerfile.api` má `ENTRYPOINT ["/app/entrypoint.sh"]`, uvicorn `--workers 4`, non-root `appuser`, healthcheck. `docker-compose.yml` používá PostgreSQL 17-alpine, healthcheck a `depends_on: service_healthy`.
- **Změněné soubory:** `infrastructure/docker/Dockerfile.api`, `infrastructure/docker/entrypoint.sh`, `infrastructure/docker/docker-compose.yml`.
- **Ověření:** `podman build` úspěšný (image ~233 MB). Běh na čisté PostgreSQL 17: `/healthz` 200, `/api/models` 4 modely, restart idempotentní, běh jako `appuser` (`uid=1000`). Negativní testy: nepřístupná DB, chybějící `SECRET_KEY`, 12znakový `SECRET_KEY`, placeholder, default DB heslo `password` a CORS `*` → exit 1 s jasnou chybou.
- **Zůstává:** `docker compose up` nebyl lokalně spuštěn (Docker daemon není dostupný; použit podman). Kompozice je ověřená `docker compose config`. U více replik API běží migrace u každé repliky — viz závěr.

### 2.2 Alembic: cesty, `settings` a inicializace

- **Původní stav:** `alembic.ini`/`env.py` obsahovaly absolutní cesty a záviselo se na cestě běžícího procesu; `settings` neexistoval (ImportError); migrace nebyla idempotentní ze všech cwd.
- **Příčina:** cesty vázané na cwd a chybějící/konfigurační import.
- **Oprava:** `alembic.ini` používá `script_location = %(here)s` a `prepend_sys_path`; `env.py` čte `DATABASE_URL` z env, escapuje `%` jako `%%` a inicializuje `settings` bez chyby. Migrace `0001_init` pracuje bezpečně z `/tmp` a podporuje SQLite i PostgreSQL.
- **Změněné soubory:** `alembic.ini`, `app/db/alembic/env.py`, `app/db/alembic/versions/0001_init.py`, `app/db/models.py`, `app/db/session.py`.
- **Ověření:** `alembic upgrade head` ze `/tmp` na čisté SQLite → counts 5 autorů, 6 kategorií, 5 licencí, 4 modelů, 0 `model_files`, 0 `collections`, 0 `collection_models`; `downgrade` → prázdno; znovu `upgrade` → sebejdoucí; PostgreSQL marker `test_fresh_postgres_migration` 1 passed.
- **Zůstává:** žádná známá. Pozor: migrace používá explicitní ID a idempotentní zkoušky podle přirozených klíčů; pro produkční velké databáze by měla být migrace pořád testovaná na kopii.

### 2.3 Závislosti a lock

- **Původní stav:** `requirements.lock.txt` obsahoval neexistující `uvicorn-standard==0.30.0`; čistá instalace z locku selhala.
- **Oprava:** balíček odebrán; lock nyní 18 balíčků; `pyproject.toml` + `uv.lock` konzistentní (41 balíčků v `uv lock`); dev závislosti `httpx`, `pytest`, `pytest-asyncio`, `pytest-cov` přidané do `pyproject.toml` (uv lock 41 balíčků).
- **Změněné soubory:** `requirements.lock.txt`, `pyproject.toml`, `uv.lock` (auto).
- **Ověření:** čistý `/tmp/fnx-lock-venv` instaluje 18 balíčků; `uv run pytest -q` → 25 passed, 1 skipped (26 celkem). PostgreSQL test 1 passed.
- **Zůstává:** `requirements.lock.txt` a `uv.lock` drží dvě pohledy na závislosti; `uv.lock` je primární pro uv, `requirements.lock.txt` pro CI/širší nástroje. Nové závislosti je nutné aktualizovat obojím způsobem.

### 2.4 Bezpečnostní defaulty

- **Původní stav:** produkce přijímala `SECRET_KEY=change-me-in-production`, default DB heslo `password` a CORS `*`; guardy v `config.py`/`middleware.py` chyběly.
- **Oprava:** `config.py` má `model_validator` pro `production`: `SECRET_KEY` ≥ 32 znaku, bez placeholderů (`change-me-in-production`, `changeme`, `secret`, …), DB URL s unikátním heslem (bez `password`), `CORS_ORIGINS` bez `*`. `middleware.py` používá allow-list z `CORS_ORIGINS`. `.env.example` je pouze template; `.gitignore` ignoruje `.env` a `.env.*` s výjimkou `.env.example`.
- **Změněné soubory:** `app/core/config.py`, `app/core/middleware.py`, `.env.example`, `.gitignore`, `infrastructure/docker/docker-compose.yml`.
- **Ověření:** 5 kontejnerových negativních testů → exit 1 (chybějící, krátký, placeholder `SECRET_KEY`, default DB heslo, CORS `*`). CORS: `http://localhost:3000` a `http://127.0.0.1:3000` dostanou `access-control-allow-origin`, `http://evil.example` ho nedostane. `git check-ignore .env` → ignorováno.
- **Zůstává:** žádná autentizace/autorizace ani rate limiting — tisknuto jako residual risk do `docs/SECURITY.md`.

### 2.5 Migrace a seed

- **Původní stav:** seed neobsahoval autora `Proprietary`, kterého odkazoval `smart-lock`; číst `smart-lock` tedy selhalo. Dokumentace uváděla 3 modely a 4 autory, kdežto migrace měla 4 modely a 5 autorů.
- **Oprava:** `0001_init.py` zakladá 5 autorů (Formnex Labs, Community Contributor, Open Makers, Professional Studio, Proprietary), 6 kategorií, 5 licencí a 4 modely (`starter-robot-arm`, `desktop-calculator`, `smart-lock`, `modular-rack`), unikátní index `ix_categories_slug`, kompatibilitu SQLite/PostgreSQL, timestamps z Pythonu a `downgrade`. Model `License` dostal `created_at`/`updated_at`; `db/session.py` má `SessionLocal`.
- **Změněné soubory:** `app/db/alembic/versions/0001_init.py`, `app/db/models.py`, `app/db/session.py`.
- **Ověření:** SQLite a PostgreSQL counts 5/6/5/4/0/0/0; FK a indexy; `downgrade` → 0; reupgrade; PostgreSQL test 1 passed. `/api/models` 200 a 4 modely (starter-robot-arm, desktop-calculator, smart-lock, modular-rack).
- **Zůstává:** `count` v odpovědi je počet vrácených řádků (max 100), ne celkový počet; chybí total/paginace. `model_files`/`collections` jsou prázdné — sporné seed dat pro PHASE 1, ne chyba.

### 2.6 Frontend: vyhledávání, navigace, texty

- **Původní stav:** `/` byla client stránka s `onSubmit` a `preventDefault`, smyšlené počty „Tisíce modely“ a „1 240“/„36“; odkazy „Kolekce“ vedly na neexistující query; české texty měly chyby (`ručte`); nav odkazy na neexistující stránky; `next/font/google` stáhl Google Fonts.
- **Oprava:** `/` je server component s nativním GET formulářem `action="/explore" method="get"` (bez JS blokace). Nový `app/explore/page.tsx` je server component s `force-dynamic`, volá `/api/models` se `q`/`category`, zachová filtr a zobrazuje stav chyby API i prázdný výsledek. Nav odkazy ukazují jen existující stránky; texty opraveny (`vypněte`); smyšlené počty a sekce Kolekce odebrány.
- **Ověření:** `/` 200 (hlavička, formulář, 6 kategorií, CSS odkaz, bez „Tisíce“, bez „Kolekce“, bez Google Fonts, bez `onSubmit`); `/explore?q=rack` → 1 výsledek (Modular Electronics Rack); `/explore?category=robotics` → 1; `/explore?q=neexistuje` → prázdný stav; `/explore?category=tools` → 0; při vypnutém API se zobrazí „API není dostupné / Zkontrolujte, že běží FastAPI“, po restartu API data vracejí.
- **Změněné soubory:** `apps/web/app/page.tsx`, `apps/web/app/explore/page.tsx` (nový), `apps/web/app/layout.tsx`, `apps/web/app/globals.css`.
- **Zůstává:** `/explore` je dynamic; pro čisté SSR/SEO je potřeba `fetch` s cache/revalidate, ale zároveň chce na každý dotaz aktuální data. Bez auth nemůže obsah záviset na uživateli.

### 2.7 Tailwind 4, fonty, ESLint, TypeScript

- **Původní stav:** chyběl `postcss.config.mjs`, `layout.tsx` neimportoval `globals.css`, v CSS byl neplatný selektor `:«redacted:secret-source»`; chyběl flat ESLint; `typescript` 7.0.2 nekompatibilní s `typescript-eslint` 8.74; `next/font/google` stahuje Google Fonts (offline build by selhal).
- **Oprava:** `postcss.config.mjs` s `@tailwindcss/postcss`, import `globals.css` v `layout.tsx`, `globals.css` podle Tailwind 4 a `:«redacted:secret-source»`, `eslint.config.mjs` (flat, `--max-warnings 0`), `typescript` 6.0.3 + `typescript-eslint` 8.74.0, systémový font stack bez Google Fonts.
- **Změněné soubory:** `apps/web/postcss.config.mjs` (nový), `apps/web/eslint.config.mjs` (nový), `apps/web/app/layout.tsx`, `apps/web/app/globals.css`, `apps/web/package.json`, `apps/web/package-lock.json`, `apps/web/tsconfig.json`.
- **Ověření:** `npm ci` OK; `npm run lint` 0; `npm run typecheck` 0; `npm run build` 0; vygenerováno CSS 20 353 B a je odkazované v HTML; žádný odkaz na Google Fonts; stránky 200.
- **Zůstává:** TypeScript je snížen na 6.0.3, protože `typescript-eslint` 8.74 nepodporuje TS 7.0. Je to dev tooling, ne produkční vlastnost; případně aktualizovat ESLint/TS do budoucna.

### 2.8 Testy a CI

- **Původní stav:** chyběly testy pro API, migrace a bezpečnost; `uv run pytest -q` selhal na `ModuleNotFoundError: No module named 'app'`; chyběl workflow.
- **Oprava:** `apps/api/tests/` (5 testovacích souborů + `conftest.py`): health, databáze/seedy, API search/filter, bezpečnostní guardy a CORS, migrace (SQLite z jiného cwd, downgrade/reupgrade, PostgreSQL marker). Přidáno `pythonpath = ["."]` v `pyproject.toml`. `.github/workflows/ci.yml` má 3 jobs: backend (SQLite + PostgreSQL migrace), frontend (`npm ci`, lint, typecheck, build, curl `/`, grep bez „Tisíce“/bez chybného formuláře) a Docker (build image, PostgreSQL 17, start, health, `/api/models` count 4 a `smart-lock`). Používají se dummy hodnoty, žádné produkční tajemství; `permissions: contents: read`.
- **Změněné soubory:** `apps/api/tests/` (nové testy + `conftest.py`), `apps/api/pyproject.toml`, `.github/workflows/ci.yml` (nový).
- **Ověření:** `uv run pytest -q` → 25 passed, 1 skipped (26); PostgreSQL marker 1 passed; `npm ci`/lint/typecheck/build 0; frontend HTTP 200 a filtry; Docker image build/run/health/data; CORS allow/deny; YAML workflow validní (3 jobs).
- **Zůstává:** GitHub Actions není lokálně spustitelný, ale workflow byl spuštěn na GitHub a run 47867928706 prošel; chybí Playwright E2E a contract testy.

### 2.9 Oprava backend CI a dokumentace (2026-12-07)

- **Původní stav:** backend job měl `working-directory: apps/api`, ale instalaci `pip install -r requirements.lock.txt`; lockfile je v kořeni repozitáře, takže job by spadl na chybějící soubor. Dokumentace (`docs/SECURITY.md`, `docs/ARCHITECTURE.md`, README) tvrdila multi-stage build, zatímco `Dockerfile.api` má jednu fázi (`FROM python:3.11-slim-bookworm`, jedno instalování závislostí, kopírování appky, `appuser`, entrypoint). Dockerfile nebyl změněn.
- **Oprava:** v `.github/workflows/ci.yml` nahrazeno `pip install -r requirements.lock.txt` za `pip install -r ../../requirements.lock.txt`. `cache-dependency-path: requirements.lock.txt` jsem nechal; `actions/setup-python` vyhodnocuje cestu vůči kořenu repozitáře, ne vůči `defaults.run.working-directory` (podle ADR setup-python), takže je to správně. Změněny jsou pouze dokumentace popisující single-stage build; žádná změna PostgreSQL service, Dockerfile ani struktury workflow.
- **Změněné soubory:** `.github/workflows/ci.yml`, `README.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `REPORT.md`, `docs/AUDIT_FIX_REPORT.md`.
- **Ověření:**
  - `cd apps/api && .venv/bin/python -m pip install -r ../../requirements.lock.txt` → všech 18 přímých požadavků z lockfile už je splněno (pip 26.3), bez chyb.
  - `cd apps/api && .venv/bin/python -m pytest -q` → **25 passed, 1 skipped** (26 collected; skip je PostgreSQL marker).
  - Podman `postgres:17-alpine` na `127.0.0.1:55433`; `TEST_DATABASE_URL='postgresql+psycopg://formnexa:***@127.0.0.1:55433/formnexa' .venv/bin/python -m pytest -q -m postgres` → **1 passed**.
  - `yaml.safe_load` na `ci.yml` → 3 joby (backend, frontend, docker); srovnání parsovaných jobů s `HEAD:.github/workflows/ci.yml`: `frontend unchanged: True`, `docker unchanged: True`; `cache-dependency-path` je `requirements.lock.txt`; instalace je `pip install -r ../../requirements.lock.txt`.
  - `git diff --check` → čisté.
  - Hledání `(?i)multi[- ]stage` → 0 zbývajících tvrzení po úpravách README/SECURITY/ARCHITECTURE.
- **Zůstává:** GitHub Actions run 47867928706 (ef178f2) prošel; frontend/docker joby se spustily a prošly. PostgreSQL 17 test běžel lokalitně v Podmanu a v rámci GitHub service v runu. Na NEXUS nebyly provedeny žádné změny.

### 2.10 Finální hardening (2026-12-07)

Tato sekce obsahuje tři zbývající nálezy z požadavku na uzavření PHASE 0 a kontrolu, která je tím potvrzena. Žádná nová homepage, autentizace, upload ani nová produktová funkce nebyly přidány.

#### 2.10.1 Bezpečnost: placeholdery z `.env.example`

- **Původní stav:** produkční guardy znaly jen některé placeholdery; konkrétní hodnoty z `.env.example` (`change...only` jako `POSTGRES_PASSWORD`, `change...ring` jako `SECRET_KEY`) nemusely být odmítnuty. Testovací `PROD_DB` mělo také default heslo, takže některé negativní testy mohly procházet z důvodu, který není cílem kontroly.
- **Oprava:** `config.py` má `_ENV_PLACEHOLDERS` a přidává ji do `_PLACEHOLDER_SECRETS` i `_DEFAULT_DB_PASSWORDS`, takže obě hodnoty jsou zakázané v produkci jak v `SECRET_KEY`, tak v `DATABASE_URL`. Test `test_env_example_placeholders_are_registered` čte aktuální hodnoty z `.env.example` a ověří, že jsou v sadách; parametrizovaný test odmítne `change...only` a `change...ring`; `test_production_accepts_unique_secret_and_database_password` ověří, že unikátní hodnoty projdou. `PROD_DB` bylo nahrazeno unikátním testem.
- **Změněné soubory:** `apps/api/app/core/config.py`, `apps/api/tests/test_security.py`.
- **Ověření:**
  - `cd apps/api && .venv/bin/python -m pytest -q -o addopts= -p no:warnings` → **29 passed, 1 skipped** (30 collected; skip je PostgreSQL marker).
  - `-k "env_example or accepts_unique"` → **4 passed** (2 parametrizované + registrace + unikátní přijetí).
  - PostgreSQL 17 migrace → **1 passed**.
  - Skutečná hesla/secrety se do testů ani logů nezapisují; testy používají unikátní testovací hodnoty.
- **Zůstává:** žádná. Guardy jsou importovány i v produkčním kontejneru; `.env.example` má komentáře, že placeholdery jsou zakázané.

#### 2.10.2 Frontend: runtime `API_BASE_URL`

- **Původní stav:** `/explore` používal `process.env.NEXT_PUBLIC_API_URL` v module-level konstantě. V produkčním buildu je to zabalené do kódu; změna adresy vyžadovala rebuild a interní adresa mohla zůstat v klientském JavaScriptu.
- **Oprava:** `app/explore/page.tsx` čte `process.env.API_BASE_URL` v serverové komponentě při každém requestu a předává ho do `fetchModels(apiBaseUrl, ...)`. Neexistuje žádná `NEXT_PUBLIC_*` proměnná. Chybový text už nezobrazuje adresu API (jen "Zkontrolujte konfiguraci API a dostupnost FastAPI" + technický detail), takže interní adresa neunikne ani do HTML chybového stavu. UI text byl upraven na "Hledejte podle slug, názvu nebo popisu."
- **Změněné soubory:** `apps/web/app/explore/page.tsx`, `.env.example`, `README.md`, `docs/ARCHITECTURE.md`.
- **Ověření (skutečně spuštěno):**
  - Čistý `next build` s `API_BASE_URL=http://127.0.0.1:18081`.
  - `next start` na portu 3111 s `API_BASE_URL=http://127.0.0.1:18082`.
  - `GET /explore?q=runtime` → 200, obsahuje `mock-b`, ne `mock-a`; stránka `Prohledávat modely`.
  - Klientské chunky `.next/static/chunks` neobsahují `18081`, `18082` ani `127.0.0.1:1808` (0 leaks).
  - S API na zavřeném portu `19999` → `/explore?q=down` 200, stav "API není dostupné", nový text, ale v HTML žádná `19999`.
  - Reálný API `http://127.0.0.1:8000`: `/explore?q=rack` → 1 výsledek `Modular Electronics Rack`; `/explore?q=does-not-exist` → prázdný stav; `/explore` → celý seznam.
- **Zůstává:** `/explore` je `force-dynamic` (žádání na každý request); to je záměr pro aktuální data. Pro čisté SSR/SEO by bylo potřeba cache/revalidate, ale to by kompromitovalo aktuální chování. API adresa není v client JS; pokud by se později používal client-side fetch, je nutné ji předat server-to-server nebo z secret store.

#### 2.10.3 Dokumentace: vyhledávání podle autora

- **Původní stav:** README uvádělo vyhledávání podle autora, ale API `q` vyhledává jen `slug`, `title` a `description`; autor není v textovém vyhledávání. UI navíc tvrdilo "nazev, popis nebo URL modelu".
- **Oprava:** podle preference přesné dokumentace před rozšířením funkcí bylo zvoleno opravit dokumentaci a UI text, ne přidávat full-text na autory. README: úvod a API sekce popisují `slug`/`title`/`description` + `category` filtr; `explore/page.tsx` má "Hledejte podle slug, názvu nebo popisu." Autor zůstává datovým polem a může být rozšířen později, ale není součástí PHASE 0.
- **Změněné soubory:** `README.md`, `apps/web/app/explore/page.tsx`.
- **Ověření:** API testy `test_models_search_by_title_slug_and_description` (a další) prochází; reálný `/explore?q=rack` → 1 výsledek, neexistující dotaz → prázdný stav. Žádná změna datového modelu nebo endpointu.

#### 2.10.4 Další kontrola

- **Docker/entrypoint:** `Dockerfile.api` má `ENTRYPOINT ["/usr/local/bin/formnexa-entrypoint"]` (dřív v dokumentaci špatně `/app/entrypoint.sh`); dokumentace byly opraveny. `podman build` → úspěch; run na čistém PostgreSQL 17 → `migrations complete`, `/healthz` 200, `/api/models` 4 modely; `podman run --rm --entrypoint id` → `uid=1000(appuser)`.
- **`.env.example`:** komentáře jasně říkají, že `POSTGRES_PASSWORD=change...only` a `SECRET_KEY=change...ring` jsou placeholdery, které produkce odmítá; žádná skutečná hodnota.
- **Repozitář/secret scan:** `git check-ignore .env` → ignorováno; `git ls-files` neobsahuje skutečné `.env`, `node_modules`, `.next`, SQLite/DB soubory (jediný `.env...` je `.env.example`); `.gitignore` má `.env*` s výjimkou `.env.example`.
- **Proměnné:** frontend používá `API_BASE_URL`; backend `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`, `POSTGRES_*`; žádný konflikt. `NEXT_PUBLIC_API_URL` už v kódu není (kontrola `grep` v `apps/web/app` a `apps/web/lib` → none; dokumentace ho zmiňuje pouze jako zakázanou náhradu).
- **Regression:** full suite 29+1, PostgreSQL 17 1, frontend lint/typecheck/build 0, runtime test. Žádná regrese z předchozích oprav.
- **Final CI:** commit `5ed4288` (final hardening) → GitHub Actions run 47881621814, all three jobs passed (Frontend 22s, Backend 29s, Docker 47s). The earlier CI fix commit `ef178f2` → run 47867928706 also passed. The workflow was not changed in the final hardening commit.

## 3. Ověřovací matice

| Kontrola | Příkaz / metoda | Výsledek |
| --- | --- | --- |
| Backend testy (SQLite) | `cd apps/api && .venv/bin/python -m pytest -q` | 29 passed, 1 skipped (30) |
| Placeholdery z `.env.example` | Production config test reading the template | `change...only`/`change...ring` rejected; valid unique values accepted |
| Frontend runtime API URL | Clean build with `API_BASE_URL=18081`, `next start` with `18082` | served `mock-b` (not `mock-a`), no client-chunk leaks |
| Frontend error state | `next start` with a closed API port (`19999`) | "API není dostupné" preserved; no internal URL in HTML |
| Explore/search (real API) | `/explore?q=rack`, `?q=does-not-exist`, `/explore` | 1 result / empty / full list |
| PostgreSQL migrace (17) | `TEST_DATABASE_URL=... .venv/bin/python -m pytest -q -m postgres` (Podman postgres:17-alpine) | 1 passed |
| Frontend lint | `cd apps/web && npm run lint` | 0 |
| Frontend typecheck | `npm run typecheck` (`tsc --noEmit`, strict) | 0 |
| Frontend build | `npm run build` (Next 16.4.6) | 0 |
| Homepage HTTP | `curl -fsS http://127.0.0.1:3000/` | 200, formulář, 6 kategorií, CSS, bez „Tisíce“/„Kolekce“ |
| Explore/search | `curl /explore?q=rack`, `?category=robotics`, `?q=neexistuje`, `?category=tools` | 1 / 1 / prázdno / 0 |
| API down → up | `next start` + restart API | „API není dostupné“ → data |
| CORS | TestClient + `Origin` | 2 povolené, 1 odmítnuté (bez ACAO) |
| Docker build | `podman build -f infrastructure/docker/Dockerfile.api .` | úspěšný (~233 MB) |
| Docker run/health/data | Podman + PostgreSQL 17, `-e RUN_MIGRATIONS=true` | `/healthz` 200, `/api/models` 4, `appuser`, restart idempotentní |
| Negativní kontejnery | 5 scénářů (missing/short/placeholder SECRET_KEY, default DB password, CORS `*`) | exit 1 |
| Compose config | `docker compose config` (s/další proměnnými) | chyby při chybějících hodnotách, správná proměnná při hodnotách |
| Lockfile | čistý venv z `requirements.lock.txt` z `apps/api` | 18 balíčků; instalace bez chyb; testy projdou |
| CI backend instalace | `cd apps/api && .venv/bin/python -m pip install -r ../../requirements.lock.txt` | 18 přímých požadavků splněno; bez chyb |
| CI workflow contract | `yaml.safe_load` + srovnání parsovaných jobů s `HEAD` | 3 joby; frontend/docker bez změny; cache path `requirements.lock.txt`; instalace `../../requirements.lock.txt` |
| Workflow YAML / GitHub Actions | `yaml.safe_load` + final run 47881621814 (and earlier 47867928706) | 3 jobs, 7/5/3 steps; both runs passed |

## 4. Co není ověřené / blokované

- **GitHub Actions:** final run 47881621814 (commit `5ed4288`) prošel všechny joby; předchozí run 47867928706 (`ef178f2`) prošel pro CI fix. Žádné blokování.
- **Docker daemon:** lokálně není dostupný (`permission denied ... /var/run/docker.sock`), proto podman. `docker compose up` nebyl spuštěn; `docker compose config` je ověřen. Image byl build/run podmanem.
- **PostgreSQL 17 v CI:** GitHub backend job měl service `postgres:17-alpine`; ten běžel i ve finálním runu 47881621814 a migrační test prošel (předchozí run 47867928706 také). Lokálně navíc použité Podman 17 a dřívější `pgserver` 16.2.
- **NEXUS:** žádné změny; vše proběhlo lokálně.
- **Produkční nasazení:** nebylo děláno; konfigurace je připravená, ale není migrace do produkce.
- **API `count`:** je počet vrácených řádků, ne celkový; při >100 modelech chybí paginace.
- **Migrace na více replikách:** každá replika by běžela `alembic upgrade head`; pro horizontální škálování je potřeba jednorázová migration job/lock.
- **Autentizace/autorace, rate limiting, upload:** v PHASE 0 nejsou; jsou v seznamu residual risk.

## 5. Doporučení a další kroky

1. Změny byly odeslány na GitHub; finální run 47881621814 (commit `5ed4288`) prošel všechny joby; předchozí run 47867928706 (`ef178f2`) prošel pro CI fix.
2. Před produkčním nasazením: nastavit `SECRET_KEY`/`POSTGRES_PASSWORD` v secret manageru, `CORS_ORIGINS` explicitně, `RUN_MIGRATIONS` přes jednorázovou migration job, přidat reverse proxy/WAF a rate limiting.
3. Přidat paginaci/total pro `/api/models` a rozhodnout, zda `count` zůstává page size.
4. Přidat Playwright E2E pro `/` a `/explore` a contract testy pro `/api/models`.
5. Po potvrzení CI pokračovat v PHASE 1 (design system), jak povolí uživatel; tím se nesmí porušit stabilita a dokumentace.

## 6. Závěr

Technický základ FORNINEXA je po opravách ověřený: API, migrace, seed, bezpečnostní guardy, Docker image, frontend a testy spolu fungují a jsou reprodukovatelně ověřené. CI install path je opravený a lokálně ověřený; GitHub Actions final run 47881621814 (commit `5ed4288`) prošel (předchozí run 47867928706 pro CI fix). Zbyly dokumentovaná omezení (lokální Docker daemon, produkční nasazení, chybějící E2E/contract testy) a řádové zlepšení (paginace, migration job, auth/rate limiting). PHASE 0 je uzavřená; PHASE 1 čeká na další pokyny.