"""Reading the shared feedback table (C3), read only (BR5.1, performance-design.md).

Each read function opens one PyMySQL connection, runs one fixed ``SELECT`` and always closes
the connection in ``finally`` (NFR6.3, NFR6.5, NFR9.7). No statement names ``email`` and no
request value ever becomes part of a statement's text (BR4.1, NFR3.1). Errors become:

- ``StorageUnavailable`` (answered 503): any failure while opening the connection
  (connect, greeting, login or the session lock limits), a lock-wait timeout (1205), a lost
  server (2006) or a lost or timed-out connection (2013);
- ``StorageError`` (answered 500): every other database error, such as a missing table.

Each exception carries only the original exception's class name and MySQL error code,
never its message text (BR5.6, NFR1.4).
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import pymysql

from app.settings import Settings

logger = logging.getLogger("analytics_api")

CONNECT_TIMEOUT_SECONDS = 5
READ_TIMEOUT_SECONDS = 3
WRITE_TIMEOUT_SECONDS = 3
SESSION_LOCK_WAIT_SECONDS = 2
INIT_COMMAND = (
    f"SET SESSION lock_wait_timeout = {SESSION_LOCK_WAIT_SECONDS}, "
    f"innodb_lock_wait_timeout = {SESSION_LOCK_WAIT_SECONDS}"
)

# Codes that mean the server is gone, did not answer in time, or a lock wait ran out: 503.
UNAVAILABLE_CODES = frozenset({1205, 2006, 2013})

PRODUCT_ROWS_SQL = "SELECT id, product, product_key, rating, created_at FROM feedback"
TOTALS_SQL = "SELECT COUNT(*), COALESCE(SUM(rating), 0) FROM feedback"
_FEEDBACK_LIST_COLUMNS = "SELECT id, product, rating, comment, created_at FROM feedback"
# One fixed statement per allowed filter (BR2.3); the filter only picks one of them.
FEEDBACK_LIST_SQL = {
    "recent": f"{_FEEDBACK_LIST_COLUMNS} ORDER BY created_at DESC, id DESC LIMIT 10",
    "high": f"{_FEEDBACK_LIST_COLUMNS} ORDER BY rating DESC, created_at DESC, id DESC LIMIT 10",
    "low": f"{_FEEDBACK_LIST_COLUMNS} ORDER BY rating ASC, created_at DESC, id DESC LIMIT 10",
}

ProductRow = tuple[int, str, str, int, datetime]
FeedbackRow = tuple[int, str, int, str, datetime]


class StorageFailureError(Exception):
    """Base for storage failures. Holds the original class name and MySQL code only."""

    def __init__(self, error_class: str, code: int | None) -> None:
        super().__init__(f"{error_class} code={code if code is not None else 'none'}")
        self.error_class = error_class
        self.code = code


class StorageUnavailable(StorageFailureError):  # noqa: N818 - name fixed by the design
    """The database could not be reached, was lost, or timed out (answered 503)."""


class StorageError(StorageFailureError):
    """Any other database failure once connected (answered 500)."""


def mysql_error_code(error: BaseException) -> int | None:
    """The MySQL error code of a PyMySQL error, or None."""
    if isinstance(error, pymysql.MySQLError) and error.args and isinstance(error.args[0], int):
        return error.args[0]
    return None


def map_query_error(error: pymysql.MySQLError) -> StorageFailureError:
    """503 for 1205, 2006 and 2013; 500 for every other database error."""
    code = mysql_error_code(error)
    if code in UNAVAILABLE_CODES:
        return StorageUnavailable(type(error).__name__, code)
    return StorageError(type(error).__name__, code)


def open_connection(settings: Settings) -> pymysql.connections.Connection:
    """Open one connection with the agreed timeouts and session lock limits."""
    return pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=settings.mysql_database,
        charset="utf8mb4",
        autocommit=True,
        connect_timeout=CONNECT_TIMEOUT_SECONDS,
        read_timeout=READ_TIMEOUT_SECONDS,
        write_timeout=WRITE_TIMEOUT_SECONDS,
        init_command=INIT_COMMAND,
    )


def _close_quietly(connection: pymysql.connections.Connection) -> None:
    try:
        connection.close()
    except Exception as error:  # noqa: BLE001 - the answer is already decided
        logger.debug("Closing the database connection failed: %s", type(error).__name__)


def _run(settings: Settings, statement: str, fetch_all: bool) -> Any:
    """Open, run ``statement`` (fixed text, no parameters), fetch, and always close."""
    try:
        connection = open_connection(settings)
    except Exception as error:  # noqa: BLE001 - every connect-phase failure is a 503
        raise StorageUnavailable(type(error).__name__, mysql_error_code(error)) from None
    try:
        with connection.cursor() as cursor:
            cursor.execute(statement)
            return cursor.fetchall() if fetch_all else cursor.fetchone()
    except pymysql.MySQLError as error:
        raise map_query_error(error) from None
    finally:
        _close_quietly(connection)


def read_product_rows(settings: Settings) -> list[ProductRow]:
    """Every row's id, product, product_key, rating and created_at (WF1, never email)."""
    return [tuple(row) for row in _run(settings, PRODUCT_ROWS_SQL, fetch_all=True)]


def read_totals(settings: Settings) -> tuple[int, int]:
    """``(total, count)``: the sum of all ratings and the number of rows, as Python ints."""
    count, total = _run(settings, TOTALS_SQL, fetch_all=False)
    return int(total), int(count)


def read_feedback_list(settings: Settings, filter_name: str) -> list[FeedbackRow]:
    """Up to 10 rows of id, product, rating, comment and created_at in the filter's order.

    ``filter_name`` must already be one of ``recent``, ``high`` or ``low`` (BR2.2); it only
    picks one of three fixed statements.
    """
    statement = FEEDBACK_LIST_SQL[filter_name]
    return [tuple(row) for row in _run(settings, statement, fetch_all=True)]
