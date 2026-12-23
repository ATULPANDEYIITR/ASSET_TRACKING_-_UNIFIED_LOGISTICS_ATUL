# ATUL Delivery Plan

## Purpose

Deliver a maintainable asset tracking and unified logistics application using the existing FastAPI, PostgreSQL, SQLAlchemy, Alembic, and static dashboard architecture. Do not add unrelated product areas.

## Definition of done

- [x] Database connection, CORS origins, scheduler startup, and Alembic database URL are environment-driven.
- [x] Fresh PostgreSQL migrations create event, notification, and automation-rule tables before realtime triggers are installed.
- [x] Dockerfile builds the API and Compose starts PostgreSQL plus the API.
- [x] Docker build context excludes local environment files and development artifacts.
- [x] All versioned API routers require a shared bearer token in production/staging; health endpoints remain public.
- [x] Browser bearer-token forwarding is restricted to the configured API origin and covered by tests.
- [x] API responses include security headers; versioned API responses use Cache-Control: no-store.
- [x] External source requests have exact-host allowlisting, public-IP DNS screening, redirect rejection, GET-only restrictions, timeout bounds, and response-size limits.
- [x] Source registry responses redact common credential fields.
- [x] External asset mappings accept only supported asset fields and have bounded keys, values, headers, and parameters.
- [x] External asset imports validate rows and isolate bad rows with database savepoints.
- [x] External sync supports purchase dates and JSON metadata with size limits.
- [x] Audit snapshots include purchase dates and asset metadata.
- [x] Asset and synchronization inputs enforce length, range, null, and pagination constraints.
- [x] Advanced asset search is paginated and returns the total match count.
- [x] UTC timestamp generation uses one timezone-aware clock helper and stores naive UTC values for existing database columns.
- [x] CI uses Node 24-compatible GitHub Actions, tests Python and browser code, and applies PostgreSQL migrations.
- [x] API container runs as UID/GID 10001 with a read-only root filesystem, dropped capabilities, no-new-privileges, and health checks.
- [x] Compose persists PostgreSQL data and source registry configuration in named volumes.
- [x] CI starts the full Compose stack, checks API health, recreates the API container, and confirms source registry volume data survives.
- [x] GitHub Actions run 51235221495 completed successfully: 43 backend tests and 4 frontend tests passed; migrations, Compose validation, Docker build, container identity, and the Compose persistence smoke test passed.
- [ ] Run a fresh local clone, install dependencies, and follow the README on a developer workstation.
- [ ] Replace the shared bearer token with a complete multi-user identity, role, and revocation system if required by deployment policy.
- [ ] Pin outbound connections to validated DNS addresses or enforce equivalent firewall/egress restrictions at the network layer.
- [ ] Audit and pin dependencies with a vulnerability remediation process.
- [ ] Complete backup/restore validation, load and performance testing, external security review, and deployment to an approved host.

## Prioritized milestones

### M1: Reproducible runtime and database setup

Environment-driven settings, database configuration, Alembic URL handling, fresh-schema migrations, API and PostgreSQL Compose orchestration, Docker context protection, non-root runtime, read-only root filesystem, persistent config volume, and health checks. **Implemented and verified by CI.**

### M2: Verification and CI

SQLite-isolated API tests, PostgreSQL migration validation, frontend syntax and browser-auth tests, Docker image construction, UID/GID verification, Compose configuration validation, full Compose startup, and source registry persistence after API recreation. **Implemented and passed.**

### M3: Application security and data integrity

Shared-token API protection, same-origin browser token forwarding, response security headers, external source allowlisting, redirect and non-public-address rejection, secret redaction, bounded responses, allowlisted asset mapping, import row isolation, metadata and date validation, audit snapshots, and paginated search. **Implemented and covered by tests. DNS pinning and full multi-user identity remain outstanding.**

### M4: Production readiness

Full user identity and roles, egress pinning/firewall rules, dependency audit and lock strategy, managed secret lifecycle, database backup/restore testing, observability, performance testing, and a deployment target with explicit credentials and network policy. **Not complete.**

## Scope and safety decisions

- The existing repository purpose and frameworks are retained.
- The scheduler defaults to disabled to prevent periodic outbound requests before an operator explicitly enables it.
- The existing development database connection remains the fallback for backwards-compatible local runs; deployments should set DATABASE_URL.
- The shared bearer token is a transitional single-operator control, not RBAC.
- Browser code never attaches the operator bearer token to a request outside the configured API origin.
- API response timestamps are generated in UTC. The helper converts to naive UTC only at the boundary because the current SQLAlchemy columns use DateTime(timezone=False).
- Source registry configuration is persisted in the Compose atul_config_data volume. PostgreSQL data remains in atul_postgres_data.
- The API root filesystem is read-only in Compose. The source config volume and /tmp tmpfs are the only intentionally writable paths.
- DNS answers are validated before an outbound request, but the HTTP transport performs its own resolution. Production use still requires a controlled host allowlist plus firewall/egress policy or DNS pinning.
- The additive operational migration keeps existing event-related tables and data during downgrade because older installations may have created them with Base.metadata.create_all.
- CI run 51235221495 passed against PostgreSQL 17. It reported 43 backend tests passed, 4 frontend tests passed, Compose startup and source-registry persistence successful, and Docker image UID/GID 10001 verified.
- CI reports one upstream Starlette/TestClient deprecation warning. Deprecated datetime.utcnow calls and the pytest asyncio fixture loop-scope warning were removed.
- The connected runtime can update GitHub directly, but a fresh developer workstation clone and browser session were not executed here.
- A backup branch was created at the starting commit. No Git tag or release is claimed.
