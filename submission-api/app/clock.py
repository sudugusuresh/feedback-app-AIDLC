"""The replaceable UTC clock (NFR8.1, BR4.3).

The route receives a ``Clock`` through the ``get_clock`` dependency and hands it to
``storage.save``, which reads it once, after the database connection is open.
Tests replace it with a fixed UTC time.
"""

from collections.abc import Callable
from datetime import UTC, datetime

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    """Return the current time as a time-zone-aware UTC datetime."""
    return datetime.now(UTC)
