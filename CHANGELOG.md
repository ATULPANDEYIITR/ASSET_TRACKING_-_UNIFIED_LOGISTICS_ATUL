# Changelog

All notable changes to ATUL are documented here.

## Unreleased

### Added
- Docker image and Docker Compose orchestration for the FastAPI service and PostgreSQL.
- Additive Alembic migration for event, notification, and automation-rule tables.
- In-memory SQLite API fixtures and broader CRUD, audit, conflict, not-found, health, and event tests.
- GitHub Actions workflow for Python syntax/lint, PostgreSQL migrations, API tests, and frontend JavaScript syntax.
- Project delivery plan and execution progress log.

### Changed
- Database URL and CORS origins are configured through environment variables.
- Scheduler startup is opt-in and defaults to disabled.
- Alembic uses the same database URL as the application.
- System and database health routes report the actual configured database dialect.
- Seed script uses the shared database session factory.

### Fixed
- Fresh Alembic upgrades no longer attempt to attach realtime triggers to event-related tables before those tables exist.
- A system status route is available at `/api/v1/system`.
- API database health checks use the injectable database dependency and avoid exposing connection exception details.
