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
- [x] Existing API tests use isolated test data instead of a developer database.
- [x] CI workflow checks Python syntax, critical lint errors, JavaScript syntax, PostgreSQL migrations, API tests, and Docker image construction.
- [x] GitHub Actions run `51227337372` completed successfully: PostgreSQL migrations passed, 9 API tests passed, frontend syntax checks passed, and the Docker image built.
- [x] README, changelog, environment example, ignore rules, plan, and progress log document the revised setup.
- [ ] Run a fresh local clone, install dependencies, start the complete stack, and follow the README end to end.
- [ ] Complete authentication and authorization for every write and administrative endpoint.
- [ ] Add an SSRF-safe outbound integration policy, including redirect and resolved-address checks.
- [ ] Audit and pin dependencies with a vulnerability remediation process.
- [ ] Complete production security review, load/performance testing, backup/restore validation, and deploy to an approved host.

## Prioritized milestones

### M1: Reproducible runtime and database setup

Environment-driven settings, database configuration, Alembic URL handling, fresh-schema migrations, Docker image, Compose orchestration, and Docker context protection. **Implemented and verified by CI.**

### M2: Verification and CI

SQLite-isolated API tests plus PostgreSQL migration validation, front-end syntax checks, and Docker image build in GitHub Actions. **Implemented and passed.**

### M3: Documentation and operational handover

Setup instructions, API map, configuration reference, database operations, troubleshooting, security boundary, and progress log. **Implemented.**

### M4: Production readiness

Authentication and authorization, outbound HTTP/SSRF controls, dependency audit and lock strategy, secret management, database backup/restore testing, observability, and a deployment target with explicit credentials and network policy. **Not complete.**

## Scope and safety decisions

- The existing repository purpose and frameworks are retained.
- The scheduler defaults to disabled to prevent periodic outbound requests before an operator explicitly enables it.
- The existing development database connection remains the fallback for backwards-compatible local runs; deployments should set `DATABASE_URL`.
- The additive operational migration keeps existing event-related tables and data during downgrade because older installations may have created them with `Base.metadata.create_all`.
- CI run `51227337372` passed against PostgreSQL 17 and confirmed all nine API tests, Python checks, frontend syntax checks, and the Docker build.
- A fresh local clone could not be executed because outbound DNS resolution to GitHub is unavailable in this runtime.
- A backup branch was created at the starting commit. The connected GitHub actions do not expose a dedicated tag-creation operation, so a Git tag was not claimed.
