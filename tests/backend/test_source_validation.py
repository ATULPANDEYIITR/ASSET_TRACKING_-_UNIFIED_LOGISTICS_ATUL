import pytest
from pydantic import ValidationError

from backend.app.api.automation import SourceCreate, SourceUpdate


def test_source_creation_rejects_non_allowlisted_host():
    with pytest.raises(ValidationError, match="ALLOWED_INTEGRATION_HOSTS"):
        SourceCreate(
            id="external",
            name="External source",
            url="https://example.com/data",
        )


def test_source_creation_rejects_unsupported_method():
    with pytest.raises(ValidationError):
        SourceCreate(
            id="external",
            name="External source",
            url="https://jsonplaceholder.typicode.com/posts",
            method="POST",
        )


def test_source_creation_limits_timeout_and_schedule():
    with pytest.raises(ValidationError):
        SourceCreate(
            id="external",
            name="External source",
            url="https://jsonplaceholder.typicode.com/posts",
            timeout=300,
        )

    with pytest.raises(ValidationError):
        SourceCreate(
            id="external",
            name="External source",
            url="https://jsonplaceholder.typicode.com/posts",
            schedule_minutes=0,
        )


def test_source_creation_rejects_restricted_headers():
    with pytest.raises(ValidationError):
        SourceCreate(
            id="external",
            name="External source",
            url="https://jsonplaceholder.typicode.com/posts",
            headers={"Host": "127.0.0.1"},
        )


def test_source_mapping_allows_only_supported_asset_fields():
    valid = SourceCreate(
        id="mapped",
        name="Mapped source",
        url="https://jsonplaceholder.typicode.com/posts",
        asset_mapping={
            "asset_code": "id",
            "name": "title",
            "purchase_date": "purchasedAt",
            "asset_metadata": "metadata",
        },
    )
    assert valid.asset_mapping["purchase_date"] == "purchasedAt"

    with pytest.raises(ValidationError, match="Unsupported asset mapping target"):
        SourceCreate(
            id="invalid-map",
            name="Invalid mapping",
            url="https://jsonplaceholder.typicode.com/posts",
            asset_mapping={"created_at": "createdAt"},
        )


def test_source_configuration_limits_headers_and_mapping_size():
    with pytest.raises(ValidationError):
        SourceCreate(
            id="large-headers",
            name="Large headers",
            url="https://jsonplaceholder.typicode.com/posts",
            headers={f"X-Test-{n}": "x" for n in range(51)},
        )

    with pytest.raises(ValidationError):
        SourceCreate(
            id="large-map",
            name="Large map",
            url="https://jsonplaceholder.typicode.com/posts",
            asset_mapping={f"custom_{n}": f"value_{n}" for n in range(21)},
        )


def test_source_update_rejects_localhost_and_null_values(api_client):
    with pytest.raises(ValidationError, match="Local"):
        SourceCreate(
            id="local",
            name="Local source",
            url="http://localhost/data",
        )

    response = api_client.put(
        "/api/v1/automation/sources/not-there",
        json={"name": None},
    )
    assert response.status_code == 422


def test_source_update_rejects_unsupported_mapping_targets():
    with pytest.raises(ValidationError):
        SourceUpdate(asset_mapping={"created_at": "timestamp"})
