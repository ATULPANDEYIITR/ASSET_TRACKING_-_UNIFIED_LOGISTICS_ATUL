import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.api.automation import SourceCreate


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
