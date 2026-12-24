"""The analytics rules as pure functions, with no input or output (BR1.1 to BR4.2).

Nothing here touches FastAPI, the database or the settings. Stored text is returned exactly
as stored: no trimming, escaping, normalisation or truncation (BR4.2).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from typing import Any

FILTERS = ("recent", "high", "low")
DEFAULT_FILTER = "recent"
UNKNOWN_FILTER_MESSAGE = "Unknown filter. Use one of: recent, high, low."


class UnknownFilterError(ValueError):
    """The ``filter`` value is not exactly ``recent``, ``high`` or ``low`` (answered 400)."""

    def __init__(self) -> None:
        super().__init__(UNKNOWN_FILTER_MESSAGE)


def parse_filter(values: Sequence[str]) -> str:
    """Decide the filter from every ``filter`` value of the query (BR2.2).

    No value means ``recent``. Only the first value is used. It must be exactly ``recent``,
    ``high`` or ``low`` in lower case; anything else, an empty value included, is refused.
    """
    if not values:
        return DEFAULT_FILTER
    first = values[0]
    if first not in FILTERS:
        raise UnknownFilterError()
    return first


def round_half_up_tenths(total: int, count: int) -> str:
    """``total / count`` rounded half up to one decimal, as text (BR3.1).

    Whole-number arithmetic only: ``floor(10 * total / count + 0.5)`` tenths, which equals
    ``Decimal`` ROUND_HALF_UP for the positive values used here. No float is involved.
    """
    if count <= 0:
        raise ValueError("count must be positive")
    tenths = (20 * total + count) // (2 * count)
    return f"{tenths // 10}.{tenths % 10}"


def overall_rating(total: int, count: int) -> str | None:
    """The mean of every rating, or ``None`` when there is no feedback (BR2.1, BR2.5)."""
    if count == 0:
        return None
    return round_half_up_tenths(total, count)


def product_ratings(rows: Iterable[Sequence[Any]]) -> list[dict[str, Any]]:
    """Group ``(id, product, product_key, rating, created_at)`` rows into product entries.

    - one entry per stored ``product_key``, compared exactly (BR1.1);
    - every row counts once (BR1.2);
    - the display name is the product of the latest ``(created_at, id)`` row (BR1.3);
    - order: count highest first, then the case-folded display name, then the
      ``product_key`` bytes (BR1.4).
    """
    groups: dict[str, dict[str, Any]] = {}
    for row_id, product, product_key, rating, created_at in rows:
        group = groups.get(product_key)
        if group is None:
            groups[product_key] = {
                "count": 1,
                "total": rating,
                "latest": (created_at, row_id),
                "name": product,
            }
            continue
        group["count"] += 1
        group["total"] += rating
        if (created_at, row_id) > group["latest"]:
            group["latest"] = (created_at, row_id)
            group["name"] = product
    entries = [
        {
            "product_key": key,
            "display_name": group["name"],
            "feedback_count": group["count"],
            "average_rating": round_half_up_tenths(group["total"], group["count"]),
        }
        for key, group in groups.items()
    ]
    entries.sort(
        key=lambda entry: (
            -entry["feedback_count"],
            entry["display_name"].casefold(),
            entry["product_key"].encode("utf-8"),
        )
    )
    return entries


def format_created_at(value: datetime) -> str:
    """ISO 8601 UTC with ``Z``, trailing fractional zeros dropped (BR3.2, NFR8.1).

    A naive value is read as UTC, as stored by Unit 2; an aware value is converted to UTC.
    """
    if value.tzinfo is not None:
        value = value.astimezone(UTC).replace(tzinfo=None)
    text = value.isoformat(timespec="microseconds").rstrip("0").rstrip(".")
    return text + "Z"


def feedback_items(rows: Iterable[Sequence[Any]]) -> list[dict[str, Any]]:
    """Turn ``(id, product, rating, comment, created_at)`` rows into list items (WF3)."""
    return [
        {
            "id": row_id,
            "product": product,
            "rating": rating,
            "comment": comment,
            "created_at": format_created_at(created_at),
        }
        for row_id, product, rating, comment, created_at in rows
    ]
