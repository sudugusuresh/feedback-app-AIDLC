"""Storage tests (integration, against this unit's _test database): BR4.1, BR5.1, BR5.4,
BR5.5, NFR6.5, NFR6.6, NFR6.8, NFR9.2, NFR9.3. Failures are real (a closed port, a wrong
password, a dropped table) or come from the stub servers in ``tests/stubs.py``. MySQL is
never mocked."""

from __future__ import annotations

import secrets
import time
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

import pymysql
import pytest

from app import storage
from app.settings import Settings
from app.storage import StorageError, StorageUnavailable
from tests.conftest import insert_rows, recreate_table
from tests.stubs import DroppingServer, SilentServer, StallingServer

T0 = datetime(2026, 12, 24, 7, 15, 56, 123456)
T1 = datetime(2026, 12, 24, 8, 0, 0)


class ConnectionTracker:
    """Records connections opened, and ``close`` calls per connection, while tracking."""

    def __init__(self) -> None:
        self.active = False
        self.opened: list[pymysql.connections.Connection] = []
        self.closes: Counter[int] = Counter()

    @contextmanager
    def tracking(self) -> Iterator[ConnectionTracker]:
        self.active = True
        try:
            yield self
        finally:
            self.active = False

    def close_counts(self) -> list[int]:
        return [self.closes[id(connection)] for connection in self.opened]


@pytest.fixture
def tracker(monkeypatch: pytest.MonkeyPatch) -> ConnectionTracker:
    """Wrap Connection.connect and Connection.close at class level (NFR6.8)."""
    record = ConnectionTracker()
    original_connect = pymysql.connections.Connection.connect
    original_close = pymysql.connections.Connection.close

    def connect(self, *args, **kwargs):
        result = original_connect(self, *args, **kwargs)
        if record.active:
            record.opened.append(self)
        return result

    def close(self):
        if record.active:
            record.closes[id(self)] += 1
        return original_close(self)

    monkeypatch.setattr(pymysql.connections.Connection, "connect", connect)
    monkeypatch.setattr(pymysql.connections.Connection, "close", close)
    return record


def _seed(db) -> None:
    insert_rows(
        db,
        [
            ("Phone X", "phone x", "first", 5, T0),
            ("PHONE X", "phone x", "second", 3, T1),
            ("Tablet", "tablet", "third", 2, T0),
        ],
    )


# --- reads ---------------------------------------------------------------------------------


def test_read_product_rows_returns_the_five_columns_and_never_email(db, test_database) -> None:
    _seed(db)
    rows = storage.read_product_rows(test_database)
    assert sorted((row[1], row[2], row[3], row[4]) for row in rows) == sorted(
        [("Phone X", "phone x", 5, T0), ("PHONE X", "phone x", 3, T1), ("Tablet", "tablet", 2, T0)]
    )
    assert all(len(row) == 5 and isinstance(row[0], int) for row in rows)
    assert all("seed@example.com" not in row for row in rows)


def test_read_totals_returns_python_ints(db, test_database) -> None:
    assert storage.read_totals(test_database) == (0, 0)
    _seed(db)
    total, count = storage.read_totals(test_database)
    assert (total, count) == (10, 3)
    assert type(total) is int and type(count) is int


@pytest.mark.parametrize(
    ("filter_name", "comments"),
    [("recent", ["second", "third", "first"]), ("high", ["first", "second", "third"])],
)
def test_read_feedback_list_returns_ordered_rows_without_email(
    db, test_database, filter_name: str, comments: list[str]
) -> None:
    _seed(db)
    rows = storage.read_feedback_list(test_database, filter_name)
    assert [row[3] for row in rows] == comments
    assert all(len(row) == 5 for row in rows)
    assert all("seed@example.com" not in row for row in rows)


def test_read_feedback_list_asks_for_at_most_10_rows(db, test_database) -> None:
    insert_rows(db, [(f"P{i}", f"p{i}", f"c{i}", i % 5 + 1, T0) for i in range(15)])
    for filter_name in ("recent", "high", "low"):
        assert len(storage.read_feedback_list(test_database, filter_name)) == 10


def test_session_lock_limits_are_2_seconds(test_database: Settings) -> None:
    connection = storage.open_connection(test_database)
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT @@SESSION.lock_wait_timeout, @@SESSION.innodb_lock_wait_timeout")
            assert tuple(int(value) for value in cursor.fetchone()) == (2, 2)
    finally:
        connection.close()


# --- failures ------------------------------------------------------------------------------


def test_closed_port_gives_storage_unavailable_and_opens_no_connection(
    test_settings: Settings, closed_port: int, tracker: ConnectionTracker
) -> None:
    settings = test_settings.with_host("127.0.0.1").with_port(closed_port)
    with tracker.tracking(), pytest.raises(StorageUnavailable) as caught:
        storage.read_totals(settings)
    assert caught.value.code == 2003
    assert tracker.opened == []


def test_wrong_password_gives_storage_unavailable(test_database: Settings) -> None:
    wrong = test_database.with_password("wrong-" + secrets.token_hex(8))
    with pytest.raises(StorageUnavailable) as caught:
        storage.read_totals(wrong)
    assert caught.value.code == 1045
    assert wrong.mysql_password not in str(caught.value)


def test_missing_table_gives_storage_error_1146(db, test_database: Settings) -> None:
    with db.cursor() as cursor:
        cursor.execute("DROP TABLE feedback")
    try:
        for read in (
            storage.read_product_rows,
            storage.read_totals,
            lambda s: storage.read_feedback_list(s, "recent"),
        ):
            with pytest.raises(StorageError) as caught:
                read(test_database)
            assert (caught.value.error_class, caught.value.code) == ("ProgrammingError", 1146)
            assert "feedback" not in str(caught.value)  # no message text is carried
    finally:
        recreate_table(test_database)


def test_silent_server_gives_storage_unavailable_in_under_9_seconds(
    test_settings: Settings,
) -> None:
    with SilentServer() as stub:
        started = time.perf_counter()
        with pytest.raises(StorageUnavailable):
            storage.read_totals(test_settings.with_host("127.0.0.1").with_port(stub.port))
        elapsed = time.perf_counter() - started
    assert stub.reached == "accepted"
    assert stub.bytes_sent == 0
    assert elapsed < 9


def test_stalled_query_gives_storage_unavailable_in_under_9_seconds(
    test_settings: Settings,
) -> None:
    with StallingServer() as stub:
        started = time.perf_counter()
        with pytest.raises(StorageUnavailable) as caught:
            storage.read_totals(test_settings.with_host("127.0.0.1").with_port(stub.port))
        elapsed = time.perf_counter() - started
    assert stub.reached == "select_received"
    assert caught.value.code == 2013
    assert elapsed < 9


def test_dropped_connection_gives_2013(test_settings: Settings) -> None:
    with DroppingServer() as stub:
        with pytest.raises(StorageUnavailable) as caught:
            storage.read_feedback_list(
                test_settings.with_host("127.0.0.1").with_port(stub.port), "recent"
            )
    assert stub.reached == "select_received"
    assert caught.value.code == 2013


# --- the connection is closed exactly once (NFR6.8) ----------------------------------------


def test_connection_closed_exactly_once_after_success(
    test_database: Settings, tracker: ConnectionTracker
) -> None:
    with tracker.tracking():
        storage.read_totals(test_database)
    assert len(tracker.opened) == 1
    assert tracker.close_counts() == [1]


def test_connection_closed_exactly_once_after_a_query_error(
    db, test_database: Settings, tracker: ConnectionTracker
) -> None:
    with db.cursor() as cursor:
        cursor.execute("DROP TABLE feedback")
    try:
        with tracker.tracking(), pytest.raises(StorageError):
            storage.read_totals(test_database)
    finally:
        recreate_table(test_database)
    assert len(tracker.opened) == 1
    assert tracker.close_counts() == [1]


def test_connection_closed_exactly_once_after_a_lost_connection(
    test_settings: Settings, tracker: ConnectionTracker, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("DEBUG", logger="analytics_api")
    with DroppingServer() as stub, tracker.tracking():
        with pytest.raises(StorageUnavailable):
            storage.read_totals(test_settings.with_host("127.0.0.1").with_port(stub.port))
    assert len(tracker.opened) == 1
    assert tracker.close_counts() == [1]
    # PyMySQL 1.2.4 returns quietly from close() on a connection it already force-closed,
    # so nothing is logged here; the next test proves a raising close() is swallowed.
    assert [r for r in caplog.records if r.name == "analytics_api"] == []


def test_an_error_raised_by_close_is_swallowed_and_logged_at_debug(
    test_database: Settings, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("DEBUG", logger="analytics_api")
    original_close = pymysql.connections.Connection.close
    calls: list[int] = []

    def failing_close(self):
        calls.append(1)
        original_close(self)
        raise pymysql.err.Error("placeholder close failure text")

    monkeypatch.setattr(pymysql.connections.Connection, "close", failing_close)
    assert storage.read_totals(test_database) == (0, 0)
    assert calls == [1]
    lines = [(r.levelname, r.getMessage()) for r in caplog.records if r.name == "analytics_api"]
    assert lines == [("DEBUG", "Closing the database connection failed: Error")]
