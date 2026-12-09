# Shortly - FastAPI

Python port of the Express URL shortener: same routes, same JSON, same PostgreSQL schema.

## Endpoints

| Method | Path | Success | Errors |
|---|---|---|---|
| POST | /api/shorten | 201 `{shortCode, shortUrl}` | 400 invalid URL, 500 |
| GET | /api/stats/{shortCode} | 200 analytics object | 404, 500 |
| GET | /{shortCode} | 302 to `long_url` | 404, 500 |

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/DhruvPPatel2945/Shortly.git
cd Shortly
```

### 2. Create a virtual environment & install dependencies

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and set your PostgreSQL / Neon `DATABASE_URL`:

```powershell
# Windows
copy .env.example .env
```
```bash
# macOS / Linux
cp .env.example .env
```

- **Using Neon:** Paste your pooled (`-pooler`) Neon connection string into `DATABASE_URL` in `.env` (keep `?sslmode=require`).
- **Using local Docker Postgres:**
  ```bash
  docker compose up -d         # starts Postgres on port 55432 and applies sql/schema.sql
  ```

### 4. Initialize the database schema

```bash
python -m app.init_db        # safe to re-run; no-op if tables already exist
```

## Usage

### Start the server

```bash
python -m app.main           # serves on PORT from .env (default: http://localhost:3000)
```

Or with auto-reload during development:
```bash
uvicorn app.main:app --reload --port 3000
```

Interactive API docs (Swagger UI): http://localhost:3000/docs

### Example API calls

**1. Shorten a URL:**
```bash
curl -X POST http://localhost:3000/api/shorten \
  -H "Content-Type: application/json" \
  -d '{"longUrl": "https://example.com/docs"}'
```
Response (`201 Created`):
```json
{
  "shortCode": "AbC1234",
  "shortUrl": "http://localhost:3000/AbC1234"
}
```

**2. Visit / redirect a short URL:**
Open `http://localhost:3000/AbC1234` in a browser (or `curl -i http://localhost:3000/AbC1234`). It responds with `302 Found` to the original URL and logs the click.

**3. View click analytics:**
```bash
curl http://localhost:3000/api/stats/AbC1234
```

## Tests

```bash
pytest                        # 24 unit + API tests, no database needed
ruff check .
```

The API tests use an in-memory fake pool. The end-to-end tests in
`tests/test_integration.py` run against a real PostgreSQL and are skipped
unless `TEST_DATABASE_URL` is set:

```bash
set TEST_DATABASE_URL=postgresql://shortly:shortly@localhost:55432/shortly
pytest
```

They create the schema if needed and delete only the rows they create
(`https://integration.test/%`).

## Neon notes

- Use the `-pooler` host. The app connects with `statement_cache_size=0`, so PgBouncer transaction pooling works.
- `sslmode=require` is parsed out of `DATABASE_URL` and handed to asyncpg as `ssl=True`, because asyncpg does not understand libpq's sslmode parameter.
- The pool is created lazily with three connection attempts, so a database that scaled to zero does not crash startup.
- Idle connections dropped by the pooler are retried once on a fresh pool.

## Differences from the Node version

1. `createdAt` is formatted like `JSON.stringify(Date)`, for example `2026-01-01T12:00:00.000Z`.
2. `clicksPerDay[].date` is `YYYY-MM-DD`, whereas the Node app passed a `pg` Date object through JSON.
3. `schema.sql` was empty in the original repository; it is reconstructed from the README plus the queries in the controllers.
4. There is still no duplicate-URL handling: shortening the same URL twice creates two codes, exactly as before.
5. A `short_code` collision now regenerates the code (up to 5 times) instead of returning 500. The Node version had no retry, so this is the one deliberate behaviour change.
6. Wrong database credentials or a missing database fail immediately instead of retrying three times.

## Layout

```
app/main.py            application object (was src/app.js)
app/config.py          env settings (was process.env)
app/db.py              asyncpg pool (was src/db/pool.js)
app/routers/api.py     /api routes (was src/routes/apiRoutes.js)
app/routers/redirect.py /{shortCode} (was src/routes/redirectRoutes.js)
app/services/urls.py   create + resolve + click (was src/controllers/urlController.js)
app/services/stats.py  analytics (was src/controllers/statsController.js)
app/utils/             short code + URL validation (was src/utils/*)
app/schemas.py         response models
app/init_db.py         applies sql/schema.sql
sql/schema.sql         tables and indexes
docker-compose.yml     local Postgres for development
tests/                 pytest suite (fake pool + optional real database)
```
