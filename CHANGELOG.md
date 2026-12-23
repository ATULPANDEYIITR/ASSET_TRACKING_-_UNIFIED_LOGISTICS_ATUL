# Changelog

All notable changes to ATUL are documented here.

## Unreleased

### Added
- Production/staging bearer-token protection for all versioned API routers.
- Browser-tab token prompt and same-origin bearer-token forwarding for both dashboards.
- API security headers and no-store caching policy for versioned API responses.
- External integration host allowlisting, public-IP DNS screening, redirect rejection, GET-only requests, bounded timeouts, and response-size limits.
- Redaction of common credentials from source registry API responses.
- Allowlisted external asset mappings, purchase-date parsing, JSON metadata validation, and per-row savepoint isolation.
- Audit snapshots for purchase dates and asset metadata.
- Pagination for advanced asset search.
- A shared UTC timestamp helper for model defaults and service/API timestamps.
- Non-root API image, read-only root filesystem, health check, and Compose capability/security defaults.
- Persistent Compose volume for the automation source registry.
- CI Compose startup and source-registry persistence smoke test.

### Changed
- API version advanced to 0.9.0.
- Asset, synchronization, source mapping, and metadata payloads use stricter field bounds and validation.
- Compose API and database ports bind to loopback by default.
- Compose API filesystem is read-only except for /app/config and /tmp.
- CI uses Node 24-compatible GitHub Actions and verifies container UID/GID and Compose runtime persistence.

### Fixed
- A bad external record no longer poisons a complete synchronization batch.
- Failed or partial synchronization payloads are not marked unchanged in the in-memory content cache.
- Integration failures avoid persisting raw transport errors, response bodies, or credentials in sync result messages.
- Legacy UTF-8 BOM source registries load correctly.
- Dashboard bearer tokens are not forwarded to unrelated origins.
- Deprecated naive UTC creation calls have been replaced with a single UTC helper.
- Private IP validation tests exercise the DNS/IP check beyond the hostname allowlist stage.

## Verification

- GitHub Actions run 51235221495 completed successfully.
- 43 backend tests and 4 frontend-auth tests passed.
- PostgreSQL 17 migrations, Python/Ruff checks, frontend syntax, Docker build, Compose configuration, non-root identity, full API health, and registry persistence across container recreation passed.
