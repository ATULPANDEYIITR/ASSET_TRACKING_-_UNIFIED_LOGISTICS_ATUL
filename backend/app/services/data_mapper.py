ASSET_IMPORT_FIELDS = frozenset(
    {
        "asset_code",
        "name",
        "asset_type",
        "description",
        "serial_number",
        "status",
        "location",
        "owner",
        "purchase_date",
        "purchase_value",
        "current_value",
        "asset_metadata",
    }
)


def map_record(record, mapping=None):
    if not isinstance(record, dict):
        return {}

    mapping = mapping or {}
    result = {}

    for target, source in mapping.items():
        if target in ASSET_IMPORT_FIELDS and source in record:
            result[target] = record[source]

    return result


def map_records(records, mapping=None):
    result = []

    for record in records:
        if not isinstance(record, dict):
            continue

        mapped = map_record(record, mapping)
        if mapped.get("asset_code") is not None:
            result.append(mapped)

    return result
