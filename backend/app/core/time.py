from datetime import datetime, timezone


def utcnow_naive() -> datetime:
    """Return current UTC time without tzinfo for legacy TIMESTAMP columns.

    The database models currently use DateTime(timezone=False). Converting an
    aware UTC clock value to naive UTC at this boundary keeps stored values
    consistent without depending on the host's local timezone.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)
