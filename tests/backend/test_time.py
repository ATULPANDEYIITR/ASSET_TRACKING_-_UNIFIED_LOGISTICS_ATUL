from datetime import datetime, timezone

from backend.app.core.time import utcnow_naive


def test_utcnow_naive_returns_a_naive_utc_timestamp():
    value = utcnow_naive()
    reference = datetime.now(timezone.utc).replace(tzinfo=None)

    assert value.tzinfo is None
    assert abs((reference - value).total_seconds()) < 1
