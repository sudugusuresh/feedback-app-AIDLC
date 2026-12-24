"""Shared test setup for the submission API.

Order of work (BR6.4, NFR4.4):
1. At session start, read the settings and check the test database name: it must be set,
   end in ``_test`` and differ from ``MYSQL_DATABASE``. Otherwise the whole run stops
   before any database is touched.
2. Only integration tests ask for the ``test_database`` fixture. The first one makes sure
   the test database exists, then drops and recreates the ``feedback`` table in it from
   ``shared/schema.sql``, once per run. Unit tests never connect to MySQL.

No connection detail is written here: everything comes from ``submission-api/.env``.
"""

from __future__ import annotations

import socket
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pymysql
import pytest

from app.clock import Clock
from app.settings import Settings, SettingsError, load_settings

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_FILE = REPO_ROOT / "shared" / "schema.sql"
EXAMPLES_DIR = REPO_ROOT / "shared" / "examples"

FIXED_NOW = datetime(2026, 12, 24, 7, 15, 56, 123456, tzinfo=UTC)


def unsafe_test_database_reason(settings: Settings) -> str | None:
    """Return why the test database setting is unsafe, or None when it is safe."""
    test_db = settings.mysql_test_database
    if not test_db:
        return "MYSQL_TEST_DATABASE is not set in submission-api/.env."
    if not test_db.endswith("_test"):
        return "MYSQL_TEST_DATABASE must end in _test."
    if test_db.lower() == settings.mysql_database.lower():
        return "MYSQL_TEST_DATABASE must name a different database from MYSQL_DATABASE."
    return None


def session_stop_message(loader: Callable[[], Settings] = load_settings) -> str | None:
    """The message that stops the run before any database is touched, or None when safe.

    It only reads settings (``loader``) and checks names; it never opens a connection.
    """
    try:
        settings = loader()
    except SettingsError as error:
        return f"Test run stopped: {error}"
    problem = unsafe_test_database_reason(settings)
    if problem is not None:
        return f"Test run stopped before touching any database: {problem}"
    return None


def pytest_sessionstart(session: pytest.Session) -> None:
    message = session_stop_message(load_settings)
    if message is not None:
        pytest.exit(message, returncode=4)


def quote_identifier(name: str) -> str:
    """Quote a MySQL identifier with backticks."""
    return "`" + name.replace("`", "``") + "`"


def connect(settings: Settings, database: str | None = None, **kwargs: object):
    """Open a plain PyMySQL connection for test setup and read-back."""
    return pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=database,
        charset="utf8mb4",
        autocommit=True,
        connect_timeout=5,
        **kwargs,
    )


@pytest.fixture(scope="session")
def base_settings() -> Settings:
    """The settings from submission-api/.env (main database named by MYSQL_DATABASE)."""
    return load_settings()


@pytest.fixture(scope="session")
def test_settings(base_settings: Settings) -> Settings:
    """Settings pointed at the test database. Safe: the guard ran at session start."""
    assert unsafe_test_database_reason(base_settings) is None
    return base_settings.with_database(base_settings.mysql_test_database or "")


@pytest.fixture(scope="session")
def test_database(test_settings: Settings) -> Settings:
    """Make sure the test database exists and holds a fresh feedback table."""
    from app.create_schema import apply_schema

    name = test_settings.mysql_database
    assert name.endswith("_test")
    try:
        server = connect(test_settings)
    except pymysql.MySQLError as error:
        code = error.args[0] if error.args else "?"
        pytest.exit(
            "Cannot reach the MySQL server named in submission-api/.env "
            f"({type(error).__name__} code={code}). Start MySQL and check .env.",
            returncode=3,
        )
    try:
        with server.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS {quote_identifier(name)} " "CHARACTER SET utf8mb4"
            )
    finally:
        server.close()

    connection = connect(test_settings, database=name)
    try:
        with connection.cursor() as cursor:
            cursor.execute("DROP TABLE IF EXISTS feedback")
        apply_schema(connection, SCHEMA_FILE)
    finally:
        connection.close()
    return test_settings


@pytest.fixture
def db(test_database: Settings) -> Iterator[pymysql.connections.Connection]:
    """A connection to the test database, with the feedback table present and empty."""
    from app.create_schema import apply_schema

    connection = connect(test_database, database=test_database.mysql_database)
    apply_schema(connection, SCHEMA_FILE)
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM feedback")
    try:
        yield connection
    finally:
        connection.close()
        # A test may have dropped the table; put it back for the next test.
        restore = connect(test_database, database=test_database.mysql_database)
        try:
            apply_schema(restore, SCHEMA_FILE)
        finally:
            restore.close()


def count_rows(connection: pymysql.connections.Connection, where: str = "", *params) -> int:
    """Count feedback rows, optionally with a WHERE clause using %s parameters."""
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT COUNT(*) FROM feedback {where}", params)
        return int(cursor.fetchone()[0])


@pytest.fixture
def closed_port() -> int:
    """A local TCP port that nothing listens on: bound once, then released."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def unreachable_settings(test_database: Settings, closed_port: int) -> Settings:
    """Test settings that point at a closed local port, so every connect fails."""
    return replace(test_database, mysql_host="127.0.0.1", mysql_port=closed_port)


@pytest.fixture
def fixed_clock() -> Clock:
    """A clock that always answers FIXED_NOW (UTC)."""
    return lambda: FIXED_NOW


@pytest.fixture
def client(test_database: Settings, fixed_clock: Clock):
    """A TestClient whose settings point at the test database and whose clock is fixed."""
    from fastapi.testclient import TestClient

    from app.main import app, get_clock, get_settings

    app.dependency_overrides[get_settings] = lambda: test_database
    app.dependency_overrides[get_clock] = lambda: fixed_clock
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
