from backend.app.models.asset import Asset
from backend.app.services.asset_sync_service import synchronize_assets


def test_bad_external_row_does_not_abort_valid_rows(db_session):
    result = synchronize_assets(
        db=db_session,
        records=[
            {
                "asset_code": "ATUL-BAD-001",
                "name": "Invalid negative amount",
                "asset_type": "Equipment",
                "purchase_value": -10,
            },
            {
                "asset_code": "ATUL-GOOD-001",
                "name": "Valid external asset",
                "asset_type": "Equipment",
                "purchase_value": 125.50,
                "current_value": 100,
            },
        ],
        source="pytest",
    )

    assert result == {
        "records_found": 2,
        "records_created": 1,
        "records_updated": 0,
        "records_failed": 1,
    }
    asset = (
        db_session.query(Asset)
        .filter(Asset.asset_code == "ATUL-GOOD-001")
        .one()
    )
    assert asset.purchase_value == 125.50


def test_duplicate_serial_number_fails_only_the_conflicting_row(db_session):
    result = synchronize_assets(
        db=db_session,
        records=[
            {
                "asset_code": "ATUL-SERIAL-001",
                "name": "First device",
                "asset_type": "Equipment",
                "serial_number": "SERIAL-UNIQUE",
            },
            {
                "asset_code": "ATUL-SERIAL-002",
                "name": "Second device",
                "asset_type": "Equipment",
                "serial_number": "SERIAL-UNIQUE",
            },
            {
                "asset_code": "ATUL-SERIAL-003",
                "name": "Third device",
                "asset_type": "Equipment",
            },
        ],
        source="pytest",
    )

    assert result["records_created"] == 2
    assert result["records_failed"] == 1
    assert db_session.query(Asset).count() == 2


def test_external_sync_imports_purchase_date_and_metadata(db_session):
    result = synchronize_assets(
        db=db_session,
        records=[
            {
                "asset_code": "ATUL-META-001",
                "name": "Tracked sensor",
                "asset_type": "Sensor",
                "purchase_date": "2026-05-01T12:30:00+05:30",
                "asset_metadata": {
                    "manufacturer": "Example",
                    "warranty": {"months": 24},
                },
            }
        ],
        source="pytest",
    )

    assert result["records_created"] == 1
    asset = (
        db_session.query(Asset)
        .filter(Asset.asset_code == "ATUL-META-001")
        .one()
    )
    assert asset.purchase_date.isoformat() == "2026-05-01T07:00:00"
    assert asset.asset_metadata["warranty"]["months"] == 24


def test_external_sync_rejects_invalid_dates_and_oversized_metadata(db_session):
    result = synchronize_assets(
        db=db_session,
        records=[
            {
                "asset_code": "ATUL-DATE-BAD",
                "purchase_date": "not-a-date",
            },
            {
                "asset_code": "ATUL-META-BIG",
                "asset_metadata": {"payload": "x" * 70000},
            },
        ],
        source="pytest",
    )

    assert result["records_failed"] == 2
    assert db_session.query(Asset).count() == 0
