"""Shared test setup for the analytics API (BR6.4, WF7, NFR4.3, NFR4.4).

Order of work:
1. At session start, read the settings and check the test database name: it must be set,
   end in ``_test`` and differ from ``MYSQL_DATABASE`` ignoring letter case. Otherwise the
   whole run stops before any database is touched.
2. Only integration tests ask for the ``test_database`` fixture. The first one makes sure
   the test database exists, then drops and recreates the ``feedback`` table in it from
   ``shared/schema.sql`` (read only, never edited), once per run. Unit tests never connect.
3. The autouse ``clean_table`` fixture empties the table before each integration test.
   ``test_timing.py`` overrides it with a fixture of the same name that does nothing.
4. ``use_settings(settings)`` points the app at a changed copy of the test settings through
   ``app.dependency_overrides``; it re-checks the guard on every copy. ``.env`` is never
   edited.

No connection detail is written here: everything comes from ``analytics-api/.env``.
"""

from __future__ import annotations

import re
import socket
import threading
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import pymysql
import pytest

from app.settings import Settings, SettingsError, load_settings

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_FILE = REPO_ROOT / "shared" / "schema.sql"

INSERT_SQL = (
    "INSERT INTO feedback (product, product_key, email, comment, rating, created_at) "
    "VALUES (%s, %s, %s, %s, %s, %s)"
)


# --- the _test guard ------------------------------------------------------------------------


def guard_problem(test_name: str | None, main_name: str) -> str | None:
    """Why ``test_name`` is not a safe test database next to ``main_name``, or None."""
    if not test_name:
        return "MYSQL_TEST_DATABASE is not set in analytics-api/.env."
    if not test_name.endswith("_test"):
        return "MYSQL_TEST_DATABASE must end in _test."
    if test_name.lower() == main_name.lower():
        return "MYSQL_TEST_DATABASE must name a different database from MYSQL_DATABASE."
    return None


def unsafe_test_database_reason(settings: Settings) -> str | None:
    """Return why the test database setting is unsafe, or None when it is safe."""
    return guard_problem(settings.mysql_test_database, settings.mysql_database)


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


# --- database helpers for test setup (never part of the read-only proof) --------------------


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


def read_schema_statements(path: Path = SCHEMA_FILE) -> list[str]:
    """Return the SQL statements in ``path``, without ``--`` comment lines."""
    lines = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("--")
    ]
    return [part.strip() for part in "\n".join(lines).split(";") if part.strip()]


def apply_schema(connection: pymysql.connections.Connection) -> None:
    """Run every statement of ``shared/schema.sql`` (CREATE TABLE IF NOT EXISTS)."""
    with connection.cursor() as cursor:
        for statement in read_schema_statements():
            cursor.execute(statement)


def recreate_table(settings: Settings) -> None:
    """Drop and recreate the feedback table in the guarded test database."""
    assert guard_problem(settings.mysql_database, "") is None
    connection = connect(settings, database=settings.mysql_database)
    try:
        with connection.cursor() as cursor:
            cursor.execute("DROP TABLE IF EXISTS feedback")
        apply_schema(connection)
    finally:
        connection.close()


def insert_rows(
    connection: pymysql.connections.Connection,
    rows: Sequence[tuple[str, str, str, int, datetime]],
) -> None:
    """Insert ``(product, product_key, comment, rating, created_at)`` rows directly."""
    email = "seed@example.com"
    with connection.cursor() as cursor:
        cursor.executemany(
            INSERT_SQL,
            [
                (product, key, email, comment, rating, at)
                for product, key, comment, rating, at in rows
            ],
        )


def count_rows(connection: pymysql.connections.Connection) -> int:
    """Count the rows of the test table."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM feedback")
        return int(cursor.fetchone()[0])


# --- fixtures -------------------------------------------------------------------------------


@pytest.fixture(scope="session")
def base_settings() -> Settings:
    """The settings from analytics-api/.env (main database named by MYSQL_DATABASE)."""
    return load_settings()


@pytest.fixture(scope="session")
def test_settings(base_settings: Settings) -> Settings:
    """Settings pointed at this unit's test database. The guard is checked again here."""
    problem = unsafe_test_database_reason(base_settings)
    assert problem is None, problem
    return base_settings.with_database(base_settings.mysql_test_database or "")


@pytest.fixture(scope="session")
def test_database(test_settings: Settings) -> Settings:
    """Make sure the test database exists and holds a fresh feedback table (once per run)."""
    name = test_settings.mysql_database
    try:
        server = connect(test_settings)
    except pymysql.MySQLError as error:
        code = error.args[0] if error.args else "?"
        pytest.exit(
            "Cannot reach the MySQL server named in analytics-api/.env "
            f"({type(error).__name__} code={code}). Start MySQL and check .env.",
            returncode=3,
        )
    try:
        with server.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS {quote_identifier(name)} CHARACTER SET utf8mb4"
            )
    finally:
        server.close()
    recreate_table(test_settings)
    return test_settings


@pytest.fixture(autouse=True)
def clean_table(request: pytest.FixtureRequest) -> None:
    """Empty the test table before each integration test (unit tests are left alone)."""
    if "test_database" not in request.fixturenames:
        return
    settings: Settings = request.getfixturevalue("test_database")
    connection = connect(settings, database=settings.mysql_database)
    try:
        apply_schema(connection)
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM feedback")
    finally:
        connection.close()


@pytest.fixture
def db(test_database: Settings) -> Iterator[pymysql.connections.Connection]:
    """A setup and read-back connection to the test database."""
    connection = connect(test_database, database=test_database.mysql_database)
    try:
        yield connection
    finally:
        connection.close()


@pytest.fixture
def closed_port() -> int:
    """A local TCP port that nothing listens on: bound once, then released."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


# --- the read-only proof (BR5.1, NFR3.4, NFR6.3, NFR6.4, security-design.md) -----------------

# The fixed statements of performance-design.md, written here independently of app/storage.py
# so that a changed statement in the app fails the proof.
_FEEDBACK_SELECT = "SELECT id, product, rating, comment, created_at FROM feedback ORDER BY"
EXPECTED_STATEMENTS = {
    "/api/analytics/products": {
        "SELECT id, product, product_key, rating, created_at FROM feedback",
    },
    "/api/analytics/overall": {
        "SELECT COUNT(*), COALESCE(SUM(rating), 0) FROM feedback",
    },
    "/api/analytics/feedback": {
        f"{_FEEDBACK_SELECT} created_at DESC, id DESC LIMIT 10",
        f"{_FEEDBACK_SELECT} rating DESC, created_at DESC, id DESC LIMIT 10",
        f"{_FEEDBACK_SELECT} rating ASC, created_at DESC, id DESC LIMIT 10",
    },
}
ALLOWED_SESSION_STATEMENT = "SET SESSION lock_wait_timeout = 2, innodb_lock_wait_timeout = 2"
FORBIDDEN_WORDS = (
    "email",
    "INSERT",
    "UPDATE",
    "DELETE",
    "REPLACE",
    "CREATE",
    "ALTER",
    "DROP",
    "TRUNCATE",
    "GRANT",
    "LOCK",
    "CALL",
)
_SELECT_ALL = re.compile(r"\bSELECT\s*\*", re.IGNORECASE)
_FORBIDDEN = [(word, re.compile(rf"\b{word}\b", re.IGNORECASE)) for word in FORBIDDEN_WORDS]


def collapse(statement: str) -> str:
    """The statement with every run of whitespace collapsed to one space, trimmed."""
    return " ".join(statement.split())


def is_session_statement(statement: str) -> bool:
    return collapse(statement).casefold() == ALLOWED_SESSION_STATEMENT.casefold()


def statement_problems(path: str, statement: str) -> list[str]:
    """Every read-only rule ``statement``, sent while handling ``path``, breaks."""
    text = collapse(statement)
    problems = [f"names {word}" for word, pattern in _FORBIDDEN if pattern.search(text)]
    if _SELECT_ALL.search(text):
        problems.append("reads every column (SELECT *)")
    if is_session_statement(text):
        return problems
    if not text.upper().startswith("SELECT"):
        problems.append("is neither a SELECT nor the session time-limit statement")
    elif text not in EXPECTED_STATEMENTS.get(path, set()):
        problems.append("is not the endpoint's fixed statement")
    return problems


class StatementCapture:
    """Records ``(request number, path, statement)`` only while the app handles a request.

    A route runs in a worker thread, so the in-flight counter is guarded by a lock.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._in_flight = 0
        self._request = 0
        self._path = ""
        self.records: list[tuple[int, str, str]] = []

    def begin(self, path: str) -> None:
        with self._lock:
            self._in_flight += 1
            self._request += 1
            self._path = path

    def end(self) -> None:
        with self._lock:
            self._in_flight -= 1

    def record(self, statement: str) -> None:
        with self._lock:
            if self._in_flight > 0:
                self.records.append((self._request, self._path, statement))

    def data_statements(self) -> list[tuple[int, str, str]]:
        return [record for record in self.records if not is_session_statement(record[2])]

    def problems(self) -> list[str]:
        found = [
            f"{path}: {collapse(statement)!r} {problem}"
            for _, path, statement in self.records
            for problem in statement_problems(path, statement)
        ]
        per_request = Counter(number for number, _, _ in self.data_statements())
        found += [f"request {n} sent {c} data statements" for n, c in per_request.items() if c > 1]
        return found


def capturing(app: Any, capture: StatementCapture) -> Any:
    """Wrap the ASGI app so statements are recorded only while a request is handled."""

    async def wrapped(scope, receive, send) -> None:
        if scope["type"] != "http":
            await app(scope, receive, send)
            return
        capture.begin(scope["path"])
        try:
            await app(scope, receive, send)
        finally:
            capture.end()

    return wrapped


@pytest.fixture
def statement_capture(monkeypatch: pytest.MonkeyPatch) -> StatementCapture:
    """Wrap ``Connection.query`` at class level; every statement passes through it."""
    capture = StatementCapture()
    original_query = pymysql.connections.Connection.query

    def query(self, sql, unbuffered=False):
        capture.record(sql if isinstance(sql, str) else bytes(sql).decode("utf-8", "replace"))
        return original_query(self, sql, unbuffered)

    monkeypatch.setattr(pymysql.connections.Connection, "query", query)
    return capture


@pytest.fixture
def client(test_database: Settings, statement_capture: StatementCapture):
    """A TestClient whose settings point at the test database.

    Every statement the app sends while handling a request is captured, and the read-only
    checks run on them when the test ends, so every endpoint test is part of the proof.
    """
    from fastapi.testclient import TestClient

    from app.main import app, get_settings

    app.dependency_overrides[get_settings] = lambda: test_database
    try:
        with TestClient(
            capturing(app, statement_capture), raise_server_exceptions=False
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
    problems = statement_capture.problems()
    assert problems == [], problems


@pytest.fixture
def use_settings(base_settings: Settings) -> Iterator[Callable[[Settings], None]]:
    """Point the app at a changed copy of the test settings; the guard is checked each time.

    The copy is refused before the app is touched when its database fails the guard. The
    override is cleared when the test ends.
    """
    applied: list[object] = []

    def apply(settings: Settings) -> None:
        problem = guard_problem(settings.mysql_database, base_settings.mysql_database)
        if problem is not None:
            raise AssertionError(f"use_settings refused this copy: {problem}")
        from app.main import app, get_settings

        app.dependency_overrides[get_settings] = lambda: settings
        applied.append(app)

    yield apply
    for application in applied:
        application.dependency_overrides.clear()  # type: ignore[attr-defined]
