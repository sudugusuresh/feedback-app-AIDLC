"""Timing tests with 10,000 rows (NFR6.1, NFR6.2, NFR4.6, performance-design.md).

The table is filled once for this module with 10,000 rows over 50 products, every rating
from 1 to 5, and ``created_at`` values spread over a year with ties. The conftest
``clean_table`` fixture is turned off here, and the module empties the table when it ends.
Each test warms its endpoint up once, then times one call around the ``TestClient`` call.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from datetime import datetime, timedelta

import pytest

from app.settings import Settings
from tests.conftest import connect, count_rows, insert_rows

ROWS = 10_000
PRODUCTS = 50
START = datetime(2026, 1, 1, 0, 0, 0)
MINUTES_IN_A_YEAR = 365 * 24 * 60


@pytest.fixture(autouse=True)
def clean_table() -> None:
    """Turn off the per-test emptying of conftest for this module (it only reads)."""


def _rows() -> list[tuple[str, str, str, int, datetime]]:
    rows = []
    for i in range(ROWS):
        product = i % PRODUCTS
        # Every two rows share one created_at, so the id tie-break does real work.
        minute = (i // 2 * 97) % MINUTES_IN_A_YEAR
        rows.append(
            (
                f"Product {product}" if i % 3 else f"PRODUCT {product}",
                f"product {product}",
                f"timing comment {i}",
                (i * 7) % 5 + 1,
                START + timedelta(minutes=minute, microseconds=(i % 4) * 250_000),
            )
        )
    return rows


@pytest.fixture(scope="module", autouse=True)
def ten_thousand_rows(test_database: Settings) -> Iterator[None]:
    connection = connect(test_database, database=test_database.mysql_database)
    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM feedback")
        rows = _rows()
        assert len({row[1] for row in rows}) == PRODUCTS
        assert {row[3] for row in rows} == {1, 2, 3, 4, 5}
        insert_rows(connection, rows)
        assert count_rows(connection) == ROWS
        yield
    finally:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM feedback")
        connection.close()


def _timed(client, url: str) -> tuple[int, float, dict]:
    client.get(url)  # warm-up
    started = time.perf_counter()
    response = client.get(url)
    elapsed = time.perf_counter() - started
    return response.status_code, elapsed, response.json()


def test_products_under_1_second(client) -> None:
    status, elapsed, body = _timed(client, "/api/analytics/products")
    assert status == 200
    assert len(body["products"]) == PRODUCTS
    assert sum(entry["feedback_count"] for entry in body["products"]) == ROWS
    assert elapsed < 1.0, f"took {elapsed:.3f} s"


def test_overall_under_1_second(client) -> None:
    status, elapsed, body = _timed(client, "/api/analytics/overall")
    assert status == 200
    assert body["total_count"] == ROWS
    assert elapsed < 1.0, f"took {elapsed:.3f} s"


@pytest.mark.parametrize("filter_name", ["recent", "high", "low"])
def test_feedback_list_under_1_second(client, filter_name: str) -> None:
    status, elapsed, body = _timed(client, f"/api/analytics/feedback?filter={filter_name}")
    assert status == 200
    assert len(body["items"]) == 10
    assert elapsed < 1.0, f"took {elapsed:.3f} s"
