"""Analytics rule tests (unit, no database): BR1.1 to BR4.2, NFR4.1, NFR8.1."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

import pytest

from app.analytics import (
    UNKNOWN_FILTER_MESSAGE,
    UnknownFilterError,
    feedback_items,
    format_created_at,
    overall_rating,
    parse_filter,
    product_ratings,
    round_half_up_tenths,
)

T = datetime(2026, 12, 24, 7, 15, 56)


@pytest.mark.parametrize(
    ("total", "count", "expected"),
    [(9, 4, "2.3"), (47, 20, "2.4"), (15, 4, "3.8"), (13, 4, "3.3"), (16, 4, "4.0"), (7, 3, "2.3")],
)
def test_rounding_examples(total: int, count: int, expected: str) -> None:
    assert round_half_up_tenths(total, count) == expected


def test_rounding_matches_decimal_round_half_up_for_counts_1_to_200() -> None:
    for count in range(1, 201):
        for total in range(count, 5 * count + 1):
            exact = (Decimal(total) / Decimal(count)).quantize(Decimal("0.1"), ROUND_HALF_UP)
            assert round_half_up_tenths(total, count) == str(exact), (total, count)


def test_overall_rating_is_null_for_no_feedback_and_the_mean_otherwise() -> None:
    assert overall_rating(0, 0) is None
    assert overall_rating(16, 4) == "4.0"  # AC2.2.1: 5, 5, 5 and 1
    assert overall_rating(13, 4) == "3.3"  # AC2.2.2: 3, 3, 3 and 4


def test_four_spellings_make_one_entry_named_by_the_latest_row() -> None:
    """AC2.1.1: saved in this order, all with key "phone x"."""
    rows = [
        (1, "Phone X", "phone x", 5, T),
        (2, "PHONE X", "phone x", 4, T + timedelta(seconds=1)),
        (3, "phone x", "phone x", 4, T + timedelta(seconds=2)),
        (4, "phone  x", "phone x", 2, T + timedelta(seconds=3)),
    ]
    assert product_ratings(rows) == [
        {
            "product_key": "phone x",
            "display_name": "phone  x",
            "feedback_count": 4,
            "average_rating": "3.8",
        }
    ]


def test_equal_created_at_is_broken_by_the_higher_id() -> None:
    rows = [(7, "Later id", "k", 3, T), (3, "Earlier id", "k", 3, T)]
    assert product_ratings(rows)[0]["display_name"] == "Later id"


def test_product_order_count_then_case_folded_name_then_key_bytes() -> None:
    rows = [
        (1, "banana", "banana", 5, T),
        (2, "Apple", "apple", 4, T),
        (3, "cherry", "cherry", 1, T),
        (4, "cherry", "cherry", 1, T),
        (5, "Straße", "straße", 2, T),
        (6, "STRASSE", "strasse", 3, T),
        (7, "Éclair", "éclair", 3, T),
        (8, "zebra", "zebra", 3, T),
        (9, "café", "café", 4, T),
        (10, "Same", "same b", 4, T),
        (11, "same", "same a", 4, T),
    ]
    order = [(entry["display_name"], entry["product_key"]) for entry in product_ratings(rows)]
    assert order == [
        ("cherry", "cherry"),  # count 2 first
        ("Apple", "apple"),
        ("banana", "banana"),
        ("café", "café"),
        ("same", "same a"),  # equal folded names: key bytes "same a" < "same b"
        ("Same", "same b"),
        ("STRASSE", "strasse"),  # "Straße" and "STRASSE" fold equal: key bytes decide
        ("Straße", "straße"),
        ("zebra", "zebra"),
        ("Éclair", "éclair"),  # accented letters sort after z
    ]


def test_keys_are_compared_exactly_and_text_is_kept_unchanged() -> None:
    rows = [(1, " café <b>", "café", 4, T), (2, "cafe", "cafe", 2, T)]
    entries = product_ratings(rows)
    assert {entry["product_key"] for entry in entries} == {"café", "cafe"}
    assert " café <b>" in {entry["display_name"] for entry in entries}
    assert product_ratings([]) == []


@pytest.mark.parametrize(
    ("values", "expected"),
    [([], "recent"), (["high"], "high"), (["low", "high"], "low"), (["recent", "bad"], "recent")],
)
def test_filter_missing_means_recent_and_the_first_value_wins(
    values: list[str], expected: str
) -> None:
    assert parse_filter(values) == expected


@pytest.mark.parametrize(
    "values",
    [["HIGH"], [""], ["recent;DROP TABLE feedback"], ["bad", "recent"], [" low"], ["newest"]],
)
def test_any_other_filter_is_refused(values: list[str]) -> None:
    with pytest.raises(UnknownFilterError) as caught:
        parse_filter(values)
    assert (
        str(caught.value)
        == UNKNOWN_FILTER_MESSAGE
        == ("Unknown filter. Use one of: recent, high, low.")
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (datetime(2026, 12, 24, 7, 15, 56, 123456), "2026-12-24T07:15:56.123456Z"),
        (datetime(2026, 12, 24, 7, 15, 56, 500000), "2026-12-24T07:15:56.5Z"),
        (datetime(2026, 12, 24, 9, 15, 0, 250000), "2026-12-24T09:15:00.25Z"),
        (datetime(2026, 12, 24, 9, 15, 0), "2026-12-24T09:15:00Z"),
        (datetime(2026, 12, 24, 9, 15, 50, 10), "2026-12-24T09:15:50.00001Z"),
        (
            datetime(2026, 12, 24, 12, 45, 56, tzinfo=timezone(timedelta(hours=5, minutes=30))),
            "2026-12-24T07:15:56Z",
        ),
        (datetime(2026, 12, 24, 7, 15, 56, tzinfo=UTC), "2026-12-24T07:15:56Z"),
    ],
)
def test_created_at_is_iso_utc_with_z_and_no_trailing_zeros(value: datetime, expected: str) -> None:
    assert format_created_at(value) == expected


def test_feedback_items_keep_text_and_carry_exactly_five_fields() -> None:
    rows = [(5, "x'); DROP TABLE feedback;--", 1, '<script>alert("x")</script>', T)]
    assert feedback_items(rows) == [
        {
            "id": 5,
            "product": "x'); DROP TABLE feedback;--",
            "rating": 1,
            "comment": '<script>alert("x")</script>',
            "created_at": "2026-12-24T07:15:56Z",
        }
    ]
