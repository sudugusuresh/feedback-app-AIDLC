"""The read-only proof (BR4.1, BR5.1, NFR3.4, NFR6.3, NFR6.4, NFR9.9, security-design.md).

Statements are captured at ``pymysql.connections.Connection.query`` and recorded only while
the app handles a request (``tests/conftest.py``), so test setup is never part of the proof.
The ``client`` fixture also runs these checks after every endpoint test in the suite.
"""

from __future__ import annotations

from datetime import datetime

import pytest

from tests.conftest import (
    ALLOWED_SESSION_STATEMENT,
    EXPECTED_STATEMENTS,
    StatementCapture,
    collapse,
    insert_rows,
    statement_problems,
)

T = datetime(2026, 12, 24, 7, 15, 56)

REQUESTS = [
    ("/api/analytics/products", "/api/analytics/products"),
    ("/api/analytics/overall", "/api/analytics/overall"),
    ("/api/analytics/feedback", "/api/analytics/feedback"),
    ("/api/analytics/feedback?filter=recent", "/api/analytics/feedback"),
    ("/api/analytics/feedback?filter=high", "/api/analytics/feedback"),
    ("/api/analytics/feedback?filter=low", "/api/analytics/feedback"),
]


@pytest.mark.parametrize(("url", "path"), REQUESTS)
def test_each_endpoint_sends_one_fixed_select_and_the_session_statement(
    client, db, statement_capture: StatementCapture, url: str, path: str
) -> None:
    insert_rows(db, [("A", "a", "c", 4, T), ("B", "b", "c", 2, T)])
    assert statement_capture.records == []  # the setup inserts were not captured
    assert client.get(url).status_code == 200
    statements = [collapse(statement) for _, _, statement in statement_capture.records]
    data = [collapse(statement) for _, _, statement in statement_capture.data_statements()]
    assert ALLOWED_SESSION_STATEMENT in statements
    assert len(data) == 1
    assert data[0] in EXPECTED_STATEMENTS[path]
    assert statement_capture.problems() == []


def test_the_three_filters_send_three_different_fixed_statements(
    client, statement_capture: StatementCapture
) -> None:
    for name in ("recent", "high", "low"):
        assert client.get(f"/api/analytics/feedback?filter={name}").status_code == 200
    data = {collapse(statement) for _, _, statement in statement_capture.data_statements()}
    assert data == EXPECTED_STATEMENTS["/api/analytics/feedback"]
    assert all(statement.endswith("LIMIT 10") for statement in data)


def test_failed_and_refused_requests_send_no_writing_statement(
    client, statement_capture: StatementCapture
) -> None:
    client.get("/api/analytics/feedback?filter=bad")
    for method in ("POST", "PUT", "PATCH", "DELETE"):
        client.request(method, "/api/analytics/overall")
    client.get("/api/analytics/nothing")
    assert statement_capture.records == []


@pytest.mark.parametrize(
    ("statement", "problem"),
    [
        ("SELECT * FROM feedback", "reads every column (SELECT *)"),
        ("select\n  *  from feedback", "reads every column (SELECT *)"),
        ("SELECT email FROM feedback", "names email"),
        ("SELECT id, Email FROM feedback", "names email"),
        ("DELETE FROM feedback", "names DELETE"),
        ("INSERT INTO feedback VALUES (1)", "names INSERT"),
        ("UPDATE feedback SET rating = 1", "names UPDATE"),
        ("DROP TABLE feedback", "names DROP"),
        ("LOCK TABLES feedback WRITE", "names LOCK"),
        ("SET SESSION sql_mode = ''", "is neither a SELECT nor the session time-limit statement"),
        ("SELECT id FROM feedback", "is not the endpoint's fixed statement"),
    ],
)
def test_the_checker_finds_known_bad_statements(statement: str, problem: str) -> None:
    assert problem in statement_problems("/api/analytics/overall", statement)


@pytest.mark.parametrize(
    ("path", "statement"),
    [
        ("/api/analytics/overall", "SELECT  COUNT(*),\n COALESCE(SUM(rating), 0) FROM feedback"),
        (
            "/api/analytics/products",
            "SELECT id, product, product_key, rating, created_at FROM feedback",
        ),
        (
            "/api/analytics/overall",
            "set session lock_wait_timeout = 2, innodb_lock_wait_timeout = 2",
        ),
    ],
)
def test_the_checker_accepts_known_good_statements(path: str, statement: str) -> None:
    assert statement_problems(path, statement) == []
