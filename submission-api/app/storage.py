"""Saving one feedback row in MySQL (W1 steps 10 to 13, reliability-design.md).

``save`` opens one PyMySQL connection per call, reads the clock once after connecting,
runs one ``INSERT`` with bound values and always closes the connection. Errors become:

- ``StorageUnavailable`` (answered 503): any failure while opening the connection
  (including login and the session lock limits), lost connection or read timeout
  (MySQL codes 2006, 2013) and lock-wait timeout (1205);
- ``StorageError`` (answered 500): every other database error, such as a missing table.

Each exception carries only the original exception's class name and MySQL error code,
never its message text, which can quote submitted values (BR5.3).
"""

from __future__ import annotations

import logging
from datetime import UTC

import pymysql

from app.clock import Clock
from app.settings import Settings
from app.validation import FeedbackSubmission

logger = logging.getLogger("submission_api")

CONNECT_TIMEOUT_SECONDS = 5
READ_TIMEOUT_SECONDS = 3
WRITE_TIMEOUT_SECONDS = 3
SESSION_LOCK_WAIT_SECONDS = 2
INIT_COMMAND = (
    f"SET SESSION lock_wait_timeout = {SESSION_LOCK_WAIT_SECONDS}, "
    f"innodb_lock_wait_timeout = {SESSION_LOCK_WAIT_SECONDS}"
)

# Codes that mean the server is gone or did not answer in time: answered 503.
UNAVAILABLE_CODES = frozenset({1205, 2006, 2013})

INSERT_SQL = (
    "INSERT INTO feedback (product, product_key, email, comment, rating, created_at) "
    "VALUES (%s, %s, %s, %s, %s, %s)"
)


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


def save(submission: FeedbackSubmission, settings: Settings, clock: Clock) -> None:
    """Write one row for ``submission``. Raises ``StorageUnavailable`` or ``StorageError``."""
    try:
        connection = open_connection(settings)
    except Exception as error:  # noqa: BLE001 - every connect-phase failure is a 503
        raise StorageUnavailable(type(error).__name__, mysql_error_code(error)) from error

    try:
        created_at = clock().astimezone(UTC).replace(tzinfo=None)
        with connection.cursor() as cursor:
            cursor.execute(
                INSERT_SQL,
                (
                    submission.product,
                    submission.product_key,
                    submission.email,
                    submission.comment,
                    submission.rating,
                    created_at,
                ),
            )
    except pymysql.MySQLError as error:
        code = mysql_error_code(error)
        if code in UNAVAILABLE_CODES:
            raise StorageUnavailable(type(error).__name__, code) from error
        raise StorageError(type(error).__name__, code) from error
    finally:
        try:
            connection.close()
        except Exception as error:  # noqa: BLE001 - the answer is already decided
            logger.debug("Closing the database connection failed: %s", type(error).__name__)
