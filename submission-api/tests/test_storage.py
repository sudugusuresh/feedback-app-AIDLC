"""Storage tests (integration, against the _test database): BR4.2 to BR5.1, NFR3.1, NFR8.1,
NFR9.1, NFR9.5. Failures are produced for real: a closed port, a wrong password, a dropped
table, and a table lock held by a second connection. MySQL is never mocked."""

from __future__ import annotations

import threading
import time

import pytest

from app import storage
from app.settings import Settings
from app.storage import StorageError, StorageUnavailable
from app.validation import FeedbackSubmission
from tests.conftest import FIXED_NOW, connect, count_rows


def _submission(**changes: object) -> FeedbackSubmission:
    values: dict[str, object] = {
        "product": "Phone   X",
        "product_key": "phone x",
        "email": "Ravi@Example.com",
        "comment": "Great battery\nand screen 😀",
        "rating": 5,
    }
    values.update(changes)
    return FeedbackSubmission(**values)  # type: ignore[arg-type]


def _rows(db) -> list[tuple]:
    with db.cursor() as cursor:
        cursor.execute(
            "SELECT product, product_key, email, comment, rating, created_at FROM feedback "
            "ORDER BY id"
        )
        return list(cursor.fetchall())


def test_save_stores_exact_values(db, test_database: Settings, fixed_clock) -> None:
    storage.save(_submission(), test_database, fixed_clock)
    assert _rows(db) == [
        (
            "Phone   X",
            "phone x",
            "Ravi@Example.com",
            "Great battery\nand screen 😀",
            5,
            FIXED_NOW.replace(tzinfo=None),
        )
    ]


def test_created_at_is_the_clock_time_in_utc(db, test_database: Settings) -> None:
    from datetime import datetime, timedelta, timezone

    india = timezone(timedelta(hours=5, minutes=30))
    local_time = datetime(2026, 12, 24, 12, 45, 56, 123456, tzinfo=india)
    storage.save(_submission(), test_database, lambda: local_time)
    assert _rows(db)[0][5] == datetime(2026, 12, 24, 7, 15, 56, 123456)


def test_sql_looking_text_is_stored_unchanged(db, test_database: Settings, fixed_clock) -> None:
    comment = "x'); DROP TABLE feedback;--"
    product = 'O\'Brien "Pro" <b>bold</b>'
    storage.save(_submission(comment=comment, product=product), test_database, fixed_clock)
    rows = _rows(db)
    assert rows[0][0] == product
    assert rows[0][3] == comment
    assert count_rows(db) == 1  # the table is intact


def test_same_submission_twice_gives_two_rows(db, test_database: Settings, fixed_clock) -> None:
    storage.save(_submission(), test_database, fixed_clock)
    storage.save(_submission(), test_database, fixed_clock)
    assert count_rows(db) == 2


def test_closed_port_gives_storage_unavailable_within_8_seconds(
    unreachable_settings: Settings, fixed_clock
) -> None:
    started = time.monotonic()
    with pytest.raises(StorageUnavailable) as caught:
        storage.save(_submission(), unreachable_settings, fixed_clock)
    assert time.monotonic() - started < 8
    assert caught.value.error_class == "OperationalError"
    assert caught.value.code == 2003


def test_wrong_password_gives_storage_unavailable_with_code_1045(
    db, test_database: Settings, fixed_clock
) -> None:
    wrong = test_database.with_password(test_database.mysql_password + "-wrong")
    with pytest.raises(StorageUnavailable) as caught:
        storage.save(_submission(), wrong, fixed_clock)
    assert caught.value.code == 1045
    assert test_database.mysql_password not in str(caught.value)
    assert count_rows(db) == 0


def test_missing_table_gives_storage_error_with_code_1146(
    db, test_database: Settings, fixed_clock
) -> None:
    with db.cursor() as cursor:
        cursor.execute("DROP TABLE feedback")
    with pytest.raises(StorageError) as caught:
        storage.save(_submission(), test_database, fixed_clock)
    assert caught.value.code == 1146
    assert caught.value.error_class == "ProgrammingError"
    assert "feedback" not in str(caught.value)  # no message text is carried


def test_insert_blocked_by_a_table_lock_gives_storage_unavailable_and_no_row(
    db, test_database: Settings, fixed_clock
) -> None:
    locked = threading.Event()

    def hold_lock() -> None:
        holder = connect(test_database, database=test_database.mysql_database)
        try:
            with holder.cursor() as cursor:
                cursor.execute("LOCK TABLES feedback WRITE")
                locked.set()
                time.sleep(4)
                cursor.execute("UNLOCK TABLES")
        finally:
            holder.close()

    thread = threading.Thread(target=hold_lock)
    thread.start()
    assert locked.wait(5)
    comment = "blocked by a lock"
    started = time.monotonic()
    with pytest.raises(StorageUnavailable) as caught:
        storage.save(_submission(comment=comment), test_database, fixed_clock)
    elapsed = time.monotonic() - started
    thread.join()
    assert caught.value.code == 1205
    assert elapsed < 8
    assert count_rows(db, "WHERE comment = %s", comment) == 0


def test_session_lock_limits_are_2_seconds(test_database: Settings) -> None:
    connection = storage.open_connection(test_database)
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT @@SESSION.lock_wait_timeout, @@SESSION.innodb_lock_wait_timeout")
            assert tuple(int(value) for value in cursor.fetchone()) == (2, 2)
    finally:
        connection.close()
