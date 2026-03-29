from datetime import UTC, datetime


def utc_now() -> datetime:
    """Return current UTC time as a timezone-aware datetime."""
    return datetime.now(UTC)


def utc_timestamp() -> float:
    """Return current UTC time as a Unix timestamp."""
    return datetime.now(UTC).timestamp()
