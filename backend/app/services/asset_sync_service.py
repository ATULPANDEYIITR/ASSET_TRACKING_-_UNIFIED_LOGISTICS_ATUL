import json
from datetime import datetime, timezone
from backend.app.core.time import utcnow_naive
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from backend.app.models.asset import Asset
from backend.app.services.audit_service import serialize_asset, write_audit


STRING_LIMITS = {
    "asset_code": 100,
    "name": 255,
    "asset_type": 100,
    "description": 10000,
    "serial_number": 255,
    "status": 50,
    "location": 255,
    "owner": 255,
}
NUMERIC_FIELDS = {"purchase_value", "current_value"}
MAX_ASSET_VALUE = Decimal("9999999999999.99")
MAX_ASSET_METADATA_BYTES = 65536


def _normalize_purchase_date(raw_value):
    if raw_value is None:
        return None

    if isinstance(raw_value, datetime):
        parsed = raw_value
    elif isinstance(raw_value, str):
        try:
            parsed = datetime.fromisoformat(
                raw_value.strip().replace("Z", "+00:00")
            )
        except ValueError:
            raise ValueError("purchase_date must be a valid ISO-8601 date/time.") from None
    else:
        raise ValueError("purchase_date must be a valid ISO-8601 date/time.")

    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)

    return parsed


def _normalize_metadata(raw_value):
    if raw_value is None:
        return None
    if not isinstance(raw_value, dict):
        raise ValueError("asset_metadata must be a JSON object.")

    try:
        encoded = json.dumps(
            raw_value,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError):
        raise ValueError("asset_metadata must contain valid JSON values.") from None

    if len(encoded) > MAX_ASSET_METADATA_BYTES:
        raise ValueError(
            f"asset_metadata exceeds {MAX_ASSET_METADATA_BYTES} bytes."
        )

    return raw_value


def _normalize_record(item):
    if not isinstance(item, dict):
        raise ValueError("Source record must be an object.")

    asset_code = str(item.get("asset_code") or "").strip()
    if not asset_code:
        raise ValueError("Asset code is required.")
    if len(asset_code) > STRING_LIMITS["asset_code"]:
        raise ValueError("Asset code exceeds 100 characters.")

    values = {"asset_code": asset_code}

    for field, maximum in STRING_LIMITS.items():
        if field == "asset_code" or field not in item:
            continue

        raw_value = item[field]
        if raw_value is None:
            values[field] = None
            continue
        if isinstance(raw_value, (dict, list, tuple, set)):
            raise ValueError(f"{field} must be a scalar text value.")

        value = str(raw_value).strip()
        if len(value) > maximum:
            raise ValueError(f"{field} exceeds {maximum} characters.")
        if field in {"name", "asset_type", "status"} and not value:
            raise ValueError(f"{field} cannot be empty.")
        values[field] = value

    if "purchase_date" in item:
        values["purchase_date"] = _normalize_purchase_date(
            item["purchase_date"]
        )

    if "asset_metadata" in item:
        values["asset_metadata"] = _normalize_metadata(
            item["asset_metadata"]
        )

    for field in NUMERIC_FIELDS:
        if field not in item:
            continue

        raw_value = item[field]
        if raw_value is None:
            values[field] = None
            continue

        try:
            value = Decimal(str(raw_value))
        except (InvalidOperation, ValueError):
            raise ValueError(f"{field} must be a valid number.") from None

        if not value.is_finite() or value < 0 or value > MAX_ASSET_VALUE:
            raise ValueError(f"{field} must be between 0 and {MAX_ASSET_VALUE}.")

        values[field] = value.quantize(Decimal("0.01"))

    return values


def synchronize_assets(
    db: Session,
    records,
    source="AUTOMATION",
):
    created = 0
    updated = 0
    failed = 0

    for item in records:
        try:
            with db.begin_nested():
                values = _normalize_record(item)
                asset_code = values["asset_code"]

                asset = (
                    db.query(Asset)
                    .filter(Asset.asset_code == asset_code)
                    .first()
                )

                if asset is None:
                    create_values = dict(values)
                    create_values.setdefault("name", asset_code)
                    create_values.setdefault("asset_type", "External")
                    create_values.setdefault("status", "active")

                    asset = Asset(**create_values)
                    db.add(asset)
                    db.flush()

                    write_audit(
                        db=db,
                        action="SYNC_CREATE",
                        asset=asset,
                        new_data=serialize_asset(asset),
                        description="Asset created by external source synchronization.",
                        source=source,
                    )
                    created += 1
                    continue

                old_data = serialize_asset(asset)
                changed = False

                for field, value in values.items():
                    if getattr(asset, field) != value:
                        setattr(asset, field, value)
                        changed = True

                if changed:
                    asset.updated_at = utcnow_naive()
                    db.flush()
                    write_audit(
                        db=db,
                        action="SYNC_UPDATE",
                        asset=asset,
                        old_data=old_data,
                        new_data=serialize_asset(asset),
                        description="Asset updated by external source synchronization.",
                        source=source,
                    )
                    updated += 1

        except Exception:
            # A savepoint prevents one bad external row from leaving the whole
            # SQLAlchemy transaction unusable or discarding valid rows.
            failed += 1

    db.commit()

    return {
        "records_found": len(records),
        "records_created": created,
        "records_updated": updated,
        "records_failed": failed,
    }
