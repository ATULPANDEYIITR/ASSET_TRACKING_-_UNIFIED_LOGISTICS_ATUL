# ATUL: Asset Tracking & Unified Logistics

ATUL is a FastAPI and PostgreSQL application for maintaining an asset register, recording operational changes, synchronizing external data sources, processing operational events, and presenting logistics and asset intelligence in browser dashboards.

> **Deployment warning:** This repository is a development foundation, not a public-internet-ready production service. The API currently has no authentication or authorization. Source-management endpoints can initiate outbound HTTP requests and do not yet enforce an SSRF-safe destination policy. Run it only on a trusted development network until those controls are implemented and reviewed.

## Capabilities

- Asset register with create, read, update, delete, search, filters, pagination, and value summaries.
- Audit records for asset creation, updates, and deletion.
- Synchronization run records and configurable HTTP/JSON source definitions.
- Operational events, notifications, automation rules, acknowledgement, and resolution.
- Asset, financial, data-quality, and synchronization intelligence endpoints.
- PostgreSQL `LISTEN/NOTIFY` infrastructure exposed as a server-sent event stream.
- Two static browser dashboards: the asset dashboard and the operations command center.
- Alembic database migrations, Docker Compose configuration, and GitHub Actions checks.

## Architecture

```text
Browser
  |-- frontend/index.html + app.js + style.css
  |-- frontend/command-center.html + command/command-center.js + CSS
  |
  v
FastAPI (backend/app/main.py)
  |-- Asset, audit, sync, system, automation APIs
  |-- Event, notification and rule APIs
  |-- Intelligence and realtime APIs
  |
  v
SQLAlchemy / psycopg
  |
  v
PostgreSQL 17
  |-- Alembic-managed schema
  |-- LISTEN/NOTIFY triggers for realtime updates
```

The source registry is stored in `config/sources.json`. It is a local JSON file, not a database-backed multi-user registry. The checked-in entry is a sample JSONPlaceholder integration and should be reviewed before enabling scheduled synchronization.

## Requirements

- Docker Engine and Docker Compose v2 for the recommended setup.
- Python 3.12 or later for running the API and tests outside Docker.
- PostgreSQL 17 for a local non-container setup.
- Node.js only for the JavaScript syntax checks in CI; the browser UI has no Node build step.

## Quick start with Docker

1. Copy the example environment file:

   **PowerShell**
   ```powershell
   Copy-Item .env.example .env
   ```

   **macOS/Linux**
   ```bash
   cp .env.example .env
   ```

2. Start PostgreSQL and the API:

   ```bash
   docker compose up --build -d
   ```

   The API container waits for PostgreSQL, applies Alembic migrations, and then starts Uvicorn.

3. Check service status and logs:

   ```bash
   docker compose ps
   docker compose logs -f api
   ```

4. Open the API documentation and dashboards:

   - API health: http://127.0.0.1:8000/health
   - Database readiness: http://127.0.0.1:8000/api/v1/health/database
   - Interactive API docs: http://127.0.0.1:8000/docs
   - Asset dashboard: http://127.0.0.1:5500/index.html
   - Operations command center: http://127.0.0.1:5500/command-center.html

5. Start the static frontend server in a separate terminal:

   ```powershell
   python scripts/frontend_server.py
   ```

   It serves the `frontend/` directory on `127.0.0.1:5500`. Keep the API on port 8000.

To stop the containers, run `docker compose down`. Persistent PostgreSQL data remains in the `atul_postgres_data` volume. Do not use `docker compose down -v` unless you intentionally want to delete that local database volume.

## Run without Docker

Create and activate a virtual environment, install dependencies, configure `DATABASE_URL` for a reachable PostgreSQL database, then run migrations and the API.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

On macOS/Linux, activate the environment with `source .venv/bin/activate`. Set `DATABASE_URL` in `.env` to the PostgreSQL connection string for your database before running Alembic or the API.

Run the frontend in another terminal:

```bash
python scripts/frontend_server.py
```

## Configuration

Values are read from environment variables and a repository-root `.env` file. The `.env.example` values are for local development only.

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy connection string | Local PostgreSQL on port 5433 |
| `CORS_ORIGINS` | Comma-separated browser origins | localhost ports 5173 and 5500 |
| `ENABLE_SCHEDULER` | Enable the background source-sync scheduler | `false` |
| `POSTGRES_DB` | Compose PostgreSQL database | `atul` |
| `POSTGRES_USER` | Compose PostgreSQL user | `atul` |
| `POSTGRES_PASSWORD` | Compose PostgreSQL password | `atul_dev_password` |
| `POSTGRES_PORT` | Host port mapped to PostgreSQL 5432 | `5433` |
| `API_PORT` | Host port mapped to API 8000 | `8000` |

Set a unique strong `POSTGRES_PASSWORD` outside local development. Compose constructs the container-side `DATABASE_URL` using the Compose variables. The API scheduler is disabled by default so an installation does not begin polling the sample external source without an explicit decision.

## API overview

All versioned routes use the `/api/v1` prefix unless noted.

| Area | Endpoints |
|---|---|
| Service health | `GET /`, `GET /health`, `GET /api/v1/health/database` |
| Assets | `/assets`, `/assets/{asset_id}`, `/assets/search/advanced`, `/assets/statistics/summary` |
| Audit | `GET /audit` |
| Synchronization | `/synchronization`, `/synchronization/{sync_id}/complete` |
| System | `/system`, `/system/overview`, `/system/metrics` |
| Source automation | `/automation/sources`, `/automation/run`, `/automation/changes`, `/automation/scheduler` |
| Events | `/events`, `/events/summary`, `/events/notifications`, `/events/rules` |
| Intelligence | `/intelligence/dashboard`, `/intelligence/metrics`, `/intelligence/data-quality`, `/intelligence/financial`, `/intelligence/synchronization` |
| Realtime | `GET /realtime/health`, `GET /realtime/stream` |

See the generated OpenAPI document at `/openapi.json` or the interactive API docs at `/docs` for request and response schemas.

## Database operations

Apply migrations after configuring `DATABASE_URL`:

```bash
alembic upgrade head
alembic current
```

The migrations create the asset, audit, synchronization, event, notification, and automation-rule tables, plus PostgreSQL realtime triggers. The realtime trigger migration is PostgreSQL-specific.

The optional seed script inserts a small sample asset set and skips asset codes already present:

```bash
python scripts/seed_database.py
```

## Tests and quality checks

Run the API tests with:

```bash
pytest -q
```

Run the same critical Python lint and syntax checks used by CI:

```bash
python -m compileall -q backend scripts alembic
ruff check --select E9,F63,F7,F82 backend scripts alembic tests
node --check frontend/app.js
node --check frontend/command/command-center.js
```

The API tests use an isolated in-memory SQLite database through FastAPI dependency overrides. CI separately starts PostgreSQL 17 and applies the actual Alembic migrations against it.

## Troubleshooting

- **Database connection refused:** check that PostgreSQL is running and that `DATABASE_URL` uses the correct host and port. From the host, Compose PostgreSQL is exposed on port 5433 by default; from the API container, the host is `database` and the port is 5432.
- **Database readiness reports unavailable:** inspect `docker compose logs database`, confirm the credentials match, and check the PostgreSQL health status with `docker compose ps`.
- **Migration errors:** run `alembic current` and `alembic upgrade head` with the same `DATABASE_URL` used by the API. Back up any existing database before changing schema versions.
- **Dashboard cannot reach the API:** confirm the API is listening on port 8000 and that `CORS_ORIGINS` includes the exact browser origin. The command-center JavaScript currently targets `http://127.0.0.1:8000/api/v1`.
- **Frontend port is occupied:** update `scripts/frontend_server.py` before starting it, or stop the process using port 5500.
- **Scheduler is not running:** this is expected unless `ENABLE_SCHEDULER=true` is set before the API process starts.

## Security and deployment status

The current code does not implement user authentication, role-based authorization, or an administrative access boundary for source and automation endpoints. Configurable HTTP sources can cause the backend to make outbound requests, so the source registry needs an SSRF-safe destination policy and access control before it is exposed to untrusted users. CORS is a browser policy, not authentication.

Use private networking, strong database credentials, secret management, and a reverse proxy with authentication for any controlled evaluation. Do not deploy this revision to the public internet. No hosted deployment is configured in this repository, and no live URL is claimed.

The checked-in `LICENSE` file is empty. No license has been selected or granted by this change.
