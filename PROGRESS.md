# ATUL Progress

Last updated: 2026-12-23

## Repository state

- Default branch: main
- Starting commit: aeb79fd6697559a0b858dd9750f134170400ae82
- Backup branch: backup-before-agent (points to the starting commit)
- Latest commit: b304a0d6ad980df0337eccc907197df39b11b419
- Latest verified CI run: 51235221495
- CI conclusion: success

## Completed

- Verified authenticated GitHub access and repository push permission.
- Created the backup-before-agent branch before the first change.
- Inspected repository structure, API routes, models, migrations, Docker configuration, frontend entry points, tests, and repository issue/PR state.
- Made database, CORS, scheduler, and Alembic configuration environment-driven.
- Added missing events, notifications, and automation-rule migration support and corrected realtime trigger ordering.
- Added the API + PostgreSQL Docker Compose stack and Docker context protections.
- Added production/staging bearer-token protection to all versioned API routers while retaining public liveness and database readiness endpoints.
- Added dashboard bearer-token forwarding with same-origin checks against the configured API origin. Cross-origin API-like paths do not receive the operator token.
- Added API response security headers and Cache-Control: no-store for versioned API responses.
- Disabled Uvicorn's default server banner for container and documented local runs.
- Restricted external integrations to allowlisted HTTP(S) hosts, standard ports, GET requests, bounded timeouts and response sizes. Redirects are rejected.
- Screened resolved integration IP addresses for non-public destinations and documented the remaining DNS resolution time-of-check/time-of-use limitation.
- Redacted common credentials from source registry API responses and made legacy UTF-8 BOM source registries readable.
- Added safe integration error persistence and content-hash caching only after fully successful row synchronization.
- Added per-row database savepoints and validation for external asset imports.
- Added supported-field allowlists for source mappings and bounded source headers, parameters, mapping size, metadata size, and asset fields.
- Added external sync handling for purchase dates and JSON metadata, including UTC normalization.
- Added audit snapshots for purchase dates and asset metadata.
- Added pagination to advanced asset search with a stable total match count.
- Replaced deprecated datetime.utcnow calls across models, API and services with one UTC helper compatible with existing naive timestamp columns.
- Added explicit pytest async fixture loop scope. The remaining test warning is the upstream Starlette/TestClient deprecation.
- Hardened Docker: non-root UID/GID 10001, read-only root filesystem, dropped Linux capabilities, no-new-privileges, init process, temporary /tmp, and API health checks.
- Persisted the source registry under the Compose atul_config_data named volume; PostgreSQL data persists in atul_postgres_data.
- Updated GitHub Actions to Node 24-compatible action versions and added a full Compose startup/persistence smoke test.
- Updated README, CHANGELOG, PLAN, and this progress log.

## Latest verified CI

- Run 51235221495 completed successfully.
- Backend tests: 43 passed.
- Frontend authentication tests: 4 passed.
- Python compilation and critical Ruff checks: passed.
- PostgreSQL 17 migrations: passed.
- Frontend syntax checks: passed.
- Docker Compose configuration validation: passed.
- Docker image build: passed.
- Container identity: UID/GID 10001 verified.
- Compose smoke test: API started and returned healthy.
- Registry persistence test: marker remained in /app/config after forced API container recreation.
- Compose cleanup: passed.
- Warnings: one upstream Starlette/TestClient deprecation warning remains. The deprecated UTC timestamp and pytest asyncio loop-scope warnings were removed.

## Remaining production blockers

- Authentication is a single shared operator token, not a multi-user identity, role, or revocation system.
- DNS answers are screened before the HTTP client connects but are not pinned to the exact resolved address. Production requires strict egress firewall policy or connection pinning.
- Dependencies remain unpinned. A separate vulnerability audit and reproducible lock/constraints strategy are outstanding.
- A fresh developer-machine clone and browser session were not performed. CI verifies the complete Docker Compose API and database startup.
- No production host, managed secrets, ingress policy, backup/restore process, or deployment credentials were available.
- The checked-in LICENSE file is empty; no license has been selected or granted by these changes.

## Next steps

1. Create a dependency lock/constraints strategy and run a repeatable vulnerability audit.
2. Add multi-user authentication, authorization, role management, token rotation and revocation if multiple operators are required.
3. Implement DNS pinning or enforce strict egress controls at the runtime/network layer.
4. Validate database backup and restore, performance, monitoring and alerting.
5. Perform a fresh clone and browser workflow on a developer workstation.
6. Complete an external security review and deploy only to an approved host with managed secrets and network controls.
7. Create a release tag only after production blockers are resolved and a supported tag operation is available.
