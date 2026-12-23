import pytest

from backend.app.core import security


def test_protected_api_rejects_missing_and_invalid_tokens(api_client, monkeypatch):
    monkeypatch.setattr(security, "AUTH_REQUIRED", True)
    monkeypatch.setattr(security, "API_AUTH_TOKEN", "a" * 40)

    missing = api_client.get("/api/v1/assets")
    invalid = api_client.get(
        "/api/v1/assets",
        headers={"Authorization": "Bearer incorrect-token"},
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401


def test_protected_api_accepts_configured_bearer_token(api_client, monkeypatch):
    token = "b" * 40
    monkeypatch.setattr(security, "AUTH_REQUIRED", True)
    monkeypatch.setattr(security, "API_AUTH_TOKEN", token)

    response = api_client.get(
        "/api/v1/assets",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


def test_liveness_remains_public_when_authentication_is_enabled(api_client, monkeypatch):
    monkeypatch.setattr(security, "AUTH_REQUIRED", True)
    monkeypatch.setattr(security, "API_AUTH_TOKEN", "c" * 40)

    response = api_client.get("/health")

    assert response.status_code == 200


def test_production_requires_a_long_token(monkeypatch):
    monkeypatch.setattr(security, "AUTH_REQUIRED", True)
    monkeypatch.setattr(security, "API_AUTH_TOKEN", "short")

    with pytest.raises(RuntimeError, match="32 characters"):
        security.validate_security_configuration()


def test_openapi_advertises_bearer_authentication(api_client):
    schema = api_client.get("/openapi.json").json()

    assert "ATULBearerToken" in schema["components"]["securitySchemes"]
    assert schema["paths"]["/api/v1/assets"]["get"]["security"]
