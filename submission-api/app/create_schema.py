"""The create-schema command (W2, BR6.1): ``python -m app.create_schema``.

It reads the settings, reaches the main database (``MYSQL_DATABASE``) within 5 seconds and
runs ``shared/schema.sql``, which creates the ``feedback`` table only when it is missing.
Running it again changes nothing. It never drops or alters a table, and it never prints a
connection detail: errors show only the error type and the MySQL error code.

Exit status: 0 on success, 1 when the database cannot be reached or the script fails,
2 when a setting is missing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pymysql

from app.settings import Settings, SettingsError, load_settings

SCHEMA_FILE = Path(__file__).resolve().parents[2] / "shared" / "schema.sql"


def read_schema_statements(path: Path = SCHEMA_FILE) -> list[str]:
    """Return the SQL statements in ``path``, without ``--`` comment lines."""
    lines = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("--")
    ]
    return [part.strip() for part in "\n".join(lines).split(";") if part.strip()]


def apply_schema(connection: pymysql.connections.Connection, path: Path = SCHEMA_FILE) -> None:
    """Run every statement of the schema file on ``connection``."""
    with connection.cursor() as cursor:
        for statement in read_schema_statements(path):
            cursor.execute(statement)


def _error_code(error: BaseException) -> str:
    if isinstance(error, pymysql.MySQLError) and error.args and isinstance(error.args[0], int):
        return str(error.args[0])
    return "none"


def create_schema(settings: Settings, path: Path = SCHEMA_FILE) -> None:
    """Connect to the main database and run the schema file. Raises on any failure."""
    connection = pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=settings.mysql_database,
        charset="utf8mb4",
        autocommit=True,
        connect_timeout=5,
        read_timeout=30,
        write_timeout=30,
    )
    try:
        apply_schema(connection, path)
    finally:
        connection.close()


def main() -> int:
    """Command entry point. Returns the exit status."""
    try:
        settings = load_settings()
    except SettingsError as error:
        print(f"create-schema stopped: {error}", file=sys.stderr)
        return 2
    try:
        create_schema(settings)
    except Exception as error:  # noqa: BLE001 - every failure is reported the same way
        print(
            "create-schema failed: could not create the feedback table in MYSQL_DATABASE "
            f"({type(error).__name__} code={_error_code(error)}). "
            "Check that MySQL is running and that submission-api/.env is correct.",
            file=sys.stderr,
        )
        return 1
    print("create-schema finished: the feedback table is ready in MYSQL_DATABASE.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
