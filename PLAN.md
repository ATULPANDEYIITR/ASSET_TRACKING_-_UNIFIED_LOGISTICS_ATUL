# ATUL Delivery Plan

## Purpose

Deliver a maintainable asset tracking and unified logistics application using the existing FastAPI, PostgreSQL, SQLAlchemy, Alembic, and static dashboard architecture. Do not add unrelated product areas.

## Definition of done

- [x] Database connection is configurable through environment variables.
- [x] CORS origins are configurable and scheduler startup is explicit.
- [x] Alembic reads the same database URL as the application.
- [x] Fresh PostgreSQL migrations create the event, notification, and automation-rule tables before their realtime triggers are installed.
- [x] Dockerfile builds the API and Compose starts PostgreSQL plus the API.
- [x] Docker build context excludes local `.env` files and development artifacts.
- [x] Versioned API routes require a shared bearer token in production/staging; health endpoints remain public.
- [x] External source requests have exact-host allowlisting, public-IP DNS screening, redirect rejection, GET-only restrictions, timeout bounds, and response-size limits.
- [x] Source registry responses redact common credential fields.
- [x] External asset imports validate rows and isolate bad rows with database savepoints.
- [x] Asset and synchronization inputs enforce length, range, null, and enum constraints.
- [x] API tests use isolated test data.
- [x] CI workflow checks Python syntax, critical lint errors, PostgreSQL migrations, API tests, frontend syntax, Docker build, and non-root container identity.
- [x] GitHub Actions run `51229767302` completed successfully: 33 API tests passed, migrations passed, frontend syntax checks passed, and the Docker image built.
- [ ] Run a fresh local clone, install dependencies, start the complete stack, and follow the README end to end.
- [ ] Replace shared bearer token with a full multi-user identity, role, and revocation system if required by deployment policy.
- [ ] Pin outbound connections to validated DNS addresses or enforce equivalent firewall/egress restrictions at the network layer.
- [ ] Audit and pin dependencies with a vulnerability remediation process.
- [ ] Complete production security review, load/performance testing, backup/restore validation, and deploy to an approved host.

## Prioritized milestones

### M1: Reproducible runtime and database setup

Environment-driven settings, database configuration, Alembic URL handling, fresh-schema migrations, Docker image, Compose orchestration, Docker context protection, non-root runtime, and health checks. **Implemented; the non-root image is verified by the latest CI run.**

### M2: Verification and CI

SQLite-isolated API tests plus PostgreSQL migration validation, frontend syntax checks, Docker image build, and image-user identity verification in GitHub Actions. **Implemented and passed.**

### M3: Application security and integration reliability

Shared-token API protection, request validation, external source allowlisting, redirect and non-public-address rejection, secret redaction, bounded responses, and row-isolated asset import. **Implemented and covered by tests. DNS pinning and full multi-user identity remain outstanding.**

### M4: Production readiness

Full user identity/roles, egress pinning/firewall rules, dependency audit and lock strategy, managed secret lifecycle, database backup/restore testing, observability, performance testing, and a deployment target with explicit credentials and network policy. **Not complete.**

## Scope and safety decisions

- The existing repository purpose and frameworks are retained.
- The scheduler defaults to disabled to prevent periodic outbound requests before an operator explicitly enables it.
- The existing development database connection remains the fallback for backwards-compatible local runs; deployments should set `DATABASE_URL`.
- The shared bearer token is a transitional single-operator control, not RBAC.
- DNS answers are validated before an outbound request, but the HTTP transport performs its own resolution. Production use still requires a controlled host allowlist plus firewall/egress policy or DNS pinning.
- The additive operational migration keeps existing event-related tables and data during downgrade because older installations may have created them with `Base.metadata.create_all`.
- CI run `51229767302` passed against PostgreSQL 17 and confirmed 33 API tests, Python checks, frontend syntax checks, and the Docker image build. The follow-up runtime-hardening commit adds the UID check and must receive its own CI verification.
- A fresh local clone could not be executed because outbound DNS resolution to GitHub is unavailable in this runtime.
- A backup branch was created at the starting commit. The connected GitHub actions do not expose a dedicated tag-creation operation, so a Git tag was not claimed.
