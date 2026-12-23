# ATUL: Asset Tracking & Unified Logistics

ATUL is a FastAPI and PostgreSQL application for maintaining an asset register, recording operational changes, synchronizing external data sources, processing operational events, and presenting logistics and asset intelligence in browser dashboards.

> **Deployment warning:** This repository is not yet cleared for unrestricted public-internet deployment. Production/staging mode requires a shared operator bearer token and an external integration host allowlist. The token is not a multi-user identity or role system, and DNS result pinning is not implemented. Keep the API behind private networking and egress controls until a full security review is complete.

## Capabilities

- Asset register with create, read, update, delete, search, filters, pagination, and value summaries.
- Audit records for asset creation, updates, and deletion.
- Synchronization run records and configurable HTTP/JSON source definitions.
- Operational events, notifications, automation rules, acknowledgement, and resolution.
- Asset, financial, data-quality, and synchronization intelligence endpoints.
- PostgreSQL `LISTEN/NOTIFY` infrastructure exposed as a server-sent event stream.
- Two static browser dashboards: the asset dashboard and the operations command center.
- Production/staging bearer-token protection for versioned API routes.
- External source controls for exact host allowlisting, public-address DNS screening, redirect rejection, GET-only requests, and response-size limits.
- Alembic database migrations, non-root Docker image, hardened Docker Compose configuration, and GitHub Actions checks.

## Architecture

```text
Browser
  |-- frontend/index.html + auth.js + app.js + style.css
  |-- frontend/command-center.html + auth.js + command/command-center.js + CSS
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

The source registry is stored in `config/sources.json` and persisted by the Compose `atul_config_data` volume. It is a local JSON file, not a database-backed multi-user registry. The checked-in entry is a sample JSONPlaceholder integration and should be reviewed before enabling scheduled synchronization.

## Requirements

- Docker Engine and Docker Compose v2 for the recommended setup.
- Python 3.12 or later for running the API and tests outside Docker.
- PostgreSQL 17 for a local non-container setup.
- Node.js only for JavaScript syntax checks in CI; the browser UI has no Node build step.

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

   The API container waits for PostgreSQL, applies Alembic migrations, and starts Uvicorn without its default server banner. The API runs as non-root UID/GID `10001` on a read-only root filesystem; only the named `/app/config` volume and temporary `/tmp` filesystem are writable. Compose drops Linux capabilities, enables `no-new-privileges`, uses an API health check, adds browser security headers, and disables caching for versioned API responses. Both host ports bind to loopback by default.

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

To stop the containers, run `docker compose down`. PostgreSQL data remains in the `atul_postgres_data` volume, and the source registry remains in the `atul_config_data` volume mounted at `/app/config`. Both survive API image rebuilds and container recreation. Do not use `docker compose down -v` unless you intentionally want to delete both local data volumes.

## Run without Docker

Create and activate a virtual environment, install dependencies, configure `DATABASE_URL` for a reachable PostgreSQL database, then run migrations and the API.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload --no-server-header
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
| `APP_ENV` | Runtime environment; `production` and `staging` require API authentication | `development` |
| `AUTH_REQUIRED` | Require a bearer token even outside production/staging | `false` |
| `API_AUTH_TOKEN` | Shared operator bearer token, minimum 32 characters when enabled | Empty in development |
| `ALLOWED_INTEGRATION_HOSTS` | Comma-separated exact host allowlist for external sources | `jsonplaceholder.typicode.com` |
| `MAX_INTEGRATION_RESPONSE_BYTES` | Maximum decoded response body per integration request | `2097152` (2 MiB) |
| `POSTGRES_DB` | Compose PostgreSQL database | `atul` |
| `POSTGRES_USER` | Compose PostgreSQL user | `atul` |
| `POSTGRES_PASSWORD` | Compose PostgreSQL password | `atul_dev_password` |
| `POSTGRES_PORT` | Host port mapped to PostgreSQL 5432 | `5433` |
| `API_PORT` | Host port mapped to API 8000 | `8000` |

Set a unique strong `POSTGRES_PASSWORD` outside local development. Compose constructs the container-side `DATABASE_URL` using the Compose variables. The API scheduler is disabled by default so an installation does not begin polling the sample external source without an explicit decision. External source hosts must be listed exactly in `ALLOWED_INTEGRATION_HOSTS`; requests are GET-only, do not follow redirects, screen DNS results for non-public addresses, and enforce a response-size limit.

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

See the generated OpenAPI document at `/openapi.json` or the interactive API docs at `/docs` for request and response schemas. Protected routes advertise HTTP Bearer authentication in the API documentation.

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
node --check frontend/auth.js
node --check frontend/app.js
node --check frontend/command/command-center.js
node --test tests/frontend/auth.test.js
```

API responses include `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `Permissions-Policy`; versioned API responses use `Cache-Control: no-store`. Uvicorn's default server banner is disabled in the container and documented local command.

The API tests use an isolated in-memory SQLite database through FastAPI dependency overrides. CI separately starts PostgreSQL 17, applies the actual Alembic migrations, runs the API tests, checks frontend syntax, builds the API image, verifies UID/GID `10001`, validates Compose configuration, and smoke-tests the Compose stack plus source-registry persistence across API container recreation.

## Troubleshooting

- **Database connection refused:** check that PostgreSQL is running and that `DATABASE_URL` uses the correct host and port. From the host, Compose PostgreSQL is exposed on `127.0.0.1:5433` by default; the API is exposed on `127.0.0.1:8000`. From the API container, the database host is `database` and the port is 5432. Host ports bind to loopback by default.
- **Database readiness reports unavailable:** inspect `docker compose logs database`, confirm the credentials match, and check the PostgreSQL health status with `docker compose ps`.
- **Migration errors:** run `alembic current` and `alembic upgrade head` with the same `DATABASE_URL` used by the API. Back up any existing database before changing schema versions.
- **Dashboard cannot reach the API:** confirm the API is listening on port 8000 and that `CORS_ORIGINS` includes the exact browser origin. The command-center JavaScript currently targets `http://127.0.0.1:8000/api/v1`.
- **Frontend port is occupied:** update `scripts/frontend_server.py` before starting it, or stop the process using port 5500.
- **Scheduler is not running:** this is expected unless `ENABLE_SCHEDULER=true` is set before the API process starts.

## Security and deployment status

### API authentication

Development mode keeps authentication disabled by default. Set `APP_ENV=production` or `APP_ENV=staging` to require a bearer token on every versioned API router. `/health`, `/`, and the database readiness endpoint remain available for basic health checks. Production startup fails when the token is missing or shorter than 32 characters.

Generate a random token and store it only in the deployment secret store or a local, untracked `.env` file. Example PowerShell generation:

```powershell
$bytes = New-Object byte[] 48
[System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
[Convert]::ToBase64String($bytes)
```

Set `APP_ENV=production` and `API_AUTH_TOKEN` to the generated value. The dashboards load `frontend/auth.js`, prompt for the token after an API 401 response, and keep it in the current browser tab's `sessionStorage`. A token in browser storage remains accessible to scripts running in that page; use the dashboards only on trusted devices and keep dependencies/XSS exposure under review.

This is a single shared operator token. It does not provide named users, separate roles, token rotation without coordinated deployment, per-user audit identity, or session revocation. Do not treat it as a complete enterprise identity system.

### External integration controls

Source URLs are restricted to HTTP(S), standard ports, exact hostnames in `ALLOWED_INTEGRATION_HOSTS`, and GET requests. Mapping targets are limited to supported asset fields, and JSON metadata is capped at 64 KiB. URL credentials, local/single-label hostnames, non-public DNS answers, sensitive request headers that can override transport behavior, redirects, invalid JSON responses, and oversized bodies are rejected. The automation API redacts common token, password, authorization, cookie, and key values from source responses. Source configuration remains in a local JSON file and should be protected with filesystem permissions and secret management.

DNS answers are checked before the request, but the HTTP library performs its own connection resolution. DNS pinning between validation and connection is not implemented. Keep the allowlist limited to operator-controlled or trusted service hosts and enforce outbound network restrictions at the container/host firewall. The allowlist and application checks are defense-in-depth, not a substitute for network egress policy.

### Container controls

The API image runs as UID/GID `10001`, includes an HTTP health check, and is configured in Compose with a read-only root filesystem, no-new-privileges, all Linux capabilities dropped, an init process, and a temporary filesystem for `/tmp`. The named `/app/config` volume is writable for the source registry. The API and PostgreSQL ports are exposed on host loopback only by default. These controls reduce container privileges but do not replace a full host, network, and application security review.

### Deployment boundary

CORS is a browser policy, not authentication. Use private networking, TLS, strong database credentials, managed secrets, restricted egress, backups, and a reverse proxy for any controlled deployment. No hosted deployment is configured in this repository, and no live URL is claimed.

The checked-in `LICENSE` file is empty. No license has been selected or granted by this change.
