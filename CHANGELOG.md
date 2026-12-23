# Changelog

All notable changes to ATUL are documented here.

## Unreleased

### Added
- Production/staging bearer-token protection for all versioned API routers.
- Browser-tab token prompt and bearer-token forwarding for both dashboards.
- External integration host allowlisting, public-IP DNS screening, redirect rejection, GET-only requests, bounded timeouts, and response-size limits.
- Redaction of common credentials from source registry API responses.
- Row-level savepoint handling and data validation for external asset synchronization.
- Additional tests for authentication, source validation, SSRF controls, secret redaction, BOM compatibility, asset-sync row isolation, and financial input limits.
- Non-root API image runtime, image health check, and Compose capability/security defaults.

### Changed
- API version advanced to 0.9.0.
- Asset and synchronization payloads use stricter field bounds and null/value checks.
- Compose API and database ports bind to loopback by default.
- CI verifies API image UID/GID as well as build success.

### Fixed
- A bad external record no longer poisons a complete synchronization batch.
- Failed/partial synchronization payloads are not marked unchanged in the in-memory content cache.
- Integration failures avoid persisting raw transport errors, response bodies, or credentials in sync result messages.
- Legacy UTF-8 BOM source registries load correctly.
- Private IP validation test now exercises the DNS/IP check beyond the hostname allowlist stage.
