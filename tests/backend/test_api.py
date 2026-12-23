def test_root(api_client):
    response = api_client.get("/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["application"] == "ATUL"
    assert payload["version"] == "0.9.0"


def test_liveness_health(api_client):
    response = api_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_database_health_uses_injected_database(api_client):
    response = api_client.get("/api/v1/health/database")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["database"] == "sqlite"


def test_system_status_route(api_client):
    response = api_client.get("/api/v1/system")

    assert response.status_code == 200
    payload = response.json()
    assert payload["database"] == "sqlite"
    assert payload["database_status"] == "healthy"


def test_assets_endpoint_returns_documented_shape(api_client):
    response = api_client.get("/api/v1/assets")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 0
    assert payload["assets"] == []


def test_asset_create_list_update_delete_and_audit(api_client):
    asset_payload = {
        "asset_code": "ATUL-TEST-001",
        "name": "Test laptop",
        "asset_type": "IT Equipment",
        "serial_number": "ATUL-TEST-SN-001",
        "status": "active",
        "location": "Test location",
        "owner": "Test team",
        "purchase_value": 1000,
        "current_value": 800,
    }

    created = api_client.post("/api/v1/assets", json=asset_payload)
    assert created.status_code == 201
    created_asset = created.json()
    asset_id = created_asset["id"]
    assert created_asset["asset_code"] == "ATUL-TEST-001"

    listed = api_client.get("/api/v1/assets")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["assets"][0]["id"] == asset_id

    updated = api_client.put(
        f"/api/v1/assets/{asset_id}",
        json={"name": "Updated test laptop"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated test laptop"

    audit = api_client.get("/api/v1/audit")
    assert audit.status_code == 200
    assert audit.json()["total"] == 2
    assert [item["action"] for item in audit.json()["records"]] == [
        "UPDATE",
        "CREATE",
    ]

    deleted = api_client.delete(f"/api/v1/assets/{asset_id}")
    assert deleted.status_code == 204

    missing = api_client.get(f"/api/v1/assets/{asset_id}")
    assert missing.status_code == 404


def test_duplicate_asset_code_returns_conflict(api_client):
    asset_payload = {
        "asset_code": "ATUL-DUP-001",
        "name": "Duplicate test asset",
        "asset_type": "Equipment",
    }

    first = api_client.post("/api/v1/assets", json=asset_payload)
    second = api_client.post("/api/v1/assets", json=asset_payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_missing_asset_update_returns_not_found(api_client):
    response = api_client.put(
        "/api/v1/assets/99999",
        json={"name": "Does not exist"},
    )

    assert response.status_code == 404


def test_event_creation_and_listing(api_client):
    created = api_client.post(
        "/api/v1/events",
        json={
            "event_type": "asset.test",
            "title": "Test event",
            "severity": "info",
            "source": "pytest",
        },
    )
    assert created.status_code == 200
    assert created.json()["event"]["title"] == "Test event"

    listed = api_client.get("/api/v1/events")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1



def test_asset_create_rejects_negative_financial_values(api_client):
    response = api_client.post(
        "/api/v1/assets",
        json={
            "asset_code": "ATUL-NEGATIVE-001",
            "name": "Invalid asset",
            "asset_type": "Equipment",
            "purchase_value": -1,
        },
    )

    assert response.status_code == 422


def test_asset_update_rejects_null_required_fields(api_client):
    response = api_client.put(
        "/api/v1/assets/1",
        json={"name": None},
    )

    assert response.status_code == 422


def test_asset_list_rejects_inverted_value_range(api_client):
    response = api_client.get(
        "/api/v1/assets",
        params={"min_value": 100, "max_value": 10},
    )

    assert response.status_code == 422
