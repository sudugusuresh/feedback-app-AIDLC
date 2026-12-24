"""API tests (integration, against this unit's _test database): C2, C5, WF1 to WF5,
BR1 to BR6.3, NFR2, NFR3, NFR6.6, NFR9. Settings are replaced through ``use_settings``.
Every test here also runs the read-only proof, through the ``client`` fixture."""

from __future__ import annotations

import logging
import secrets
import time
from datetime import datetime, timedelta

import pymysql
import pytest

from app.main import app, get_settings
from app.settings import Settings
from tests.conftest import connect, count_rows, insert_rows, recreate_table
from tests.stubs import SilentServer, StallingServer

ALLOWED_ORIGIN = "http://localhost:3000"
PRODUCTS = "/api/analytics/products"
OVERALL = "/api/analytics/overall"
FEEDBACK = "/api/analytics/feedback"
PATHS = (PRODUCTS, OVERALL, FEEDBACK)
MESSAGES = {
    PRODUCTS: "Could not load the product ratings.",
    OVERALL: "Could not load the overall rating.",
    FEEDBACK: "Could not load the feedback list.",
}
UNKNOWN_FILTER = {"message": "Unknown filter. Use one of: recent, high, low.", "errors": []}
PRODUCT_KEYS = {"product_key", "display_name", "feedback_count", "average_rating"}
ITEM_KEYS = {"id", "product", "rating", "comment", "created_at"}
T = datetime(2026, 12, 24, 7, 15, 56)


def _assert_error(response, status: int, message: str | None = None) -> None:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"message", "errors"}
    assert body["errors"] == []
    assert isinstance(body["message"], str) and body["message"]
    if message is not None:
        assert body["message"] == message


def _seed_list(db) -> None:
    """Five rows with rating and created_at ties (ids 1 to 5 in this order)."""
    insert_rows(
        db,
        [
            ("A", "a", "c1", 3, T),
            ("B", "b", "c2", 5, T + timedelta(hours=1)),
            ("C", "c", "c3", 5, T + timedelta(hours=1)),
            ("D", "d", "c4", 1, T + timedelta(hours=2)),
            ("E", "e", "c5", 3, T + timedelta(hours=2)),
        ],
    )


@pytest.fixture
def origin_settings(test_database: Settings) -> Settings:
    assert ALLOWED_ORIGIN in test_database.cors_origins, "tests expect the local UI origin"
    return test_database


# --- success shapes and orders -------------------------------------------------------------


def test_products_answer_has_exactly_the_contract_keys_and_order(client, db) -> None:
    insert_rows(
        db,
        [
            ("Phone X", "phone x", "c", 5, T),
            ("PHONE X", "phone x", "c", 4, T + timedelta(seconds=1)),
            ("phone x", "phone x", "c", 4, T + timedelta(seconds=2)),
            ("phone  x", "phone x", "c", 2, T + timedelta(seconds=3)),
            ("Tablet", "tablet", "c", 3, T),
            ("apple", "apple", "c", 4, T),
        ],
    )
    response = client.get(PRODUCTS)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"products"}
    assert all(set(entry) == PRODUCT_KEYS for entry in body["products"])
    assert body["products"] == [
        {
            "product_key": "phone x",
            "display_name": "phone  x",
            "feedback_count": 4,
            "average_rating": "3.8",
        },
        {
            "product_key": "apple",
            "display_name": "apple",
            "feedback_count": 1,
            "average_rating": "4.0",
        },
        {
            "product_key": "tablet",
            "display_name": "Tablet",
            "feedback_count": 1,
            "average_rating": "3.0",
        },
    ]
    assert "email" not in response.text


def test_overall_answer_is_the_mean_of_every_rating(client, db) -> None:
    insert_rows(db, [("A", "a", "c", 5, T), ("A", "a", "c", 5, T), ("A", "a", "c", 5, T)])
    insert_rows(db, [("B", "b", "c", 1, T)])
    response = client.get(OVERALL)
    assert response.status_code == 200
    assert response.json() == {"average_rating": "4.0", "total_count": 4}  # AC2.2.1


def test_repeated_submissions_are_each_counted(client, db) -> None:
    same = ("Phone X", "phone x", "same comment", 4, T)
    insert_rows(db, [same, same])
    assert client.get(OVERALL).json()["total_count"] == 2
    assert client.get(PRODUCTS).json()["products"][0]["feedback_count"] == 2


@pytest.mark.parametrize(
    ("query", "applied", "comments"),
    [
        ("", "recent", ["c5", "c4", "c3", "c2", "c1"]),
        ("?filter=recent", "recent", ["c5", "c4", "c3", "c2", "c1"]),
        ("?filter=high", "high", ["c3", "c2", "c5", "c1", "c4"]),
        ("?filter=low", "low", ["c4", "c5", "c1", "c3", "c2"]),
        ("?filter=low&filter=high", "low", ["c4", "c5", "c1", "c3", "c2"]),
        ("?filter=high&page=2&email=x", "high", ["c3", "c2", "c5", "c1", "c4"]),
    ],
)
def test_feedback_list_order_for_each_filter(
    client, db, query: str, applied: str, comments: list[str]
) -> None:
    _seed_list(db)
    response = client.get(FEEDBACK + query)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"filter", "items"}
    assert body["filter"] == applied
    assert all(set(item) == ITEM_KEYS for item in body["items"])
    assert [item["comment"] for item in body["items"]] == comments
    assert {item["created_at"] for item in body["items"]} == {
        "2026-12-24T07:15:56Z",
        "2026-12-24T08:15:56Z",
        "2026-12-24T09:15:56Z",
    }
    assert "seed@example.com" not in response.text


def test_feedback_list_holds_at_most_10_items(client, db) -> None:
    insert_rows(db, [(f"P{i}", f"p{i}", f"c{i}", i % 5 + 1, T) for i in range(15)])
    for filter_name in ("recent", "high", "low"):
        assert len(client.get(f"{FEEDBACK}?filter={filter_name}").json()["items"]) == 10


def test_extra_query_parameters_are_ignored(client, db) -> None:
    insert_rows(db, [("A", "a", "c", 2, T)])
    assert client.get(PRODUCTS + "?x=1").status_code == 200
    assert client.get(OVERALL + "?filter=bad").json() == {"average_rating": "2.0", "total_count": 1}


def test_empty_table_answers_are_successes(client) -> None:
    assert client.get(PRODUCTS).json() == {"products": []}
    assert client.get(OVERALL).json() == {"average_rating": None, "total_count": 0}
    for filter_name in ("recent", "high", "low"):
        response = client.get(f"{FEEDBACK}?filter={filter_name}")
        assert response.status_code == 200
        assert response.json() == {"filter": filter_name, "items": []}


# --- stored text comes back unchanged (AC1.1.5, AC1.3.5, NFR3.3) ---------------------------


def test_quoted_and_sql_looking_text_comes_back_unchanged(client, db) -> None:
    product = 'O\'Brien "Pro"; DROP TABLE feedback;--'
    comment = "x'); DELETE FROM feedback WHERE '1'='1"
    insert_rows(db, [(product, "o'brien key", comment, 4, T)])
    items = client.get(FEEDBACK).json()["items"]
    assert (items[0]["product"], items[0]["comment"]) == (product, comment)
    assert client.get(PRODUCTS).json()["products"][0]["display_name"] == product
    assert count_rows(db) == 1


def test_a_comment_of_1000_emoji_comes_back_intact(client, db) -> None:
    comment = "😀" * 1000
    insert_rows(db, [("Emoji", "emoji", comment, 5, T)])
    item = client.get(FEEDBACK).json()["items"][0]
    assert item["comment"] == comment
    assert len(item["comment"]) == 1000


def test_script_text_comes_back_unchanged(client, db) -> None:
    script = '<script>alert("x")</script>'
    insert_rows(db, [(script, "script", script, 3, T)])
    item = client.get(FEEDBACK).json()["items"][0]
    assert item["product"] == script and item["comment"] == script
    assert client.get(PRODUCTS).json()["products"][0]["display_name"] == script


# --- refused requests ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "query",
    [
        "?filter=",
        "?filter=HIGH",
        "?filter=newest",
        "?filter=recent;DROP%20TABLE%20feedback",
        "?filter=bad&filter=recent",
    ],
)
def test_a_bad_filter_answers_400_without_opening_a_connection(
    client, db, monkeypatch: pytest.MonkeyPatch, query: str
) -> None:
    insert_rows(db, [("A", "a", "c", 2, T)])

    def no_connect(*args: object, **kwargs: object) -> None:
        raise AssertionError("a bad filter must not open a connection")

    monkeypatch.setattr(pymysql, "connect", no_connect)
    response = client.get(FEEDBACK + query)
    assert response.status_code == 400
    assert response.json() == UNKNOWN_FILTER
    monkeypatch.undo()
    assert count_rows(db) == 1  # the table is unchanged


@pytest.mark.parametrize(
    "path",
    [
        "/api/analytics/unknown",
        "/",
        "/api/analytics/products/",
        "/api/analytics/overall/",
        "/api/analytics/feedback/",
        "/docs",
        "/redoc",
        "/openapi.json",
    ],
)
def test_unknown_paths_trailing_slashes_and_docs_answer_404(client, path: str) -> None:
    response = client.get(path, follow_redirects=False)
    _assert_error(response, 404)
    assert "location" not in response.headers


@pytest.mark.parametrize("path", PATHS)
def test_methods_other_than_get_answer_405_and_change_nothing(client, db, path: str) -> None:
    insert_rows(db, [("A", "a", "c", 2, T)])
    for method in ("POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"):
        response = client.request(method, path)
        assert response.status_code == 405, method
        if method != "HEAD":
            _assert_error(response, 405)
    assert count_rows(db) == 1


# --- CORS ----------------------------------------------------------------------------------


def _raising_settings() -> Settings:
    raise RuntimeError("forced failure inside the app")


def test_allowed_origin_gets_cors_headers_on_every_answer(
    client, db, origin_settings: Settings, use_settings, closed_port: int
) -> None:
    headers = {"Origin": ALLOWED_ORIGIN}
    answers = {
        200: client.get(OVERALL, headers=headers),
        400: client.get(FEEDBACK + "?filter=x", headers=headers),
        404: client.get("/api/nothing", headers=headers),
        405: client.post(OVERALL, headers=headers),
    }
    app.dependency_overrides[get_settings] = _raising_settings
    answers[500] = client.get(PRODUCTS, headers=headers)
    use_settings(origin_settings.with_host("127.0.0.1").with_port(closed_port))
    answers[503] = client.get(FEEDBACK, headers=headers)
    for status, response in answers.items():
        assert response.status_code == status
        assert response.headers.get("access-control-allow-origin") == ALLOWED_ORIGIN
        assert "access-control-allow-credentials" not in response.headers
    _assert_error(answers[500], 500, MESSAGES[PRODUCTS])
    _assert_error(answers[503], 503, MESSAGES[FEEDBACK])


def test_unknown_origin_gets_no_cors_header(client) -> None:
    for response in (
        client.get(OVERALL, headers={"Origin": "http://evil.example"}),
        client.get("/api/nothing", headers={"Origin": "http://evil.example"}),
    ):
        assert "access-control-allow-origin" not in response.headers


def test_preflight_from_the_allowed_origin_succeeds(client, origin_settings: Settings) -> None:
    response = client.options(
        FEEDBACK,
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert "GET" in response.headers["access-control-allow-methods"]
    assert "POST" not in response.headers["access-control-allow-methods"]
    assert "content-type" in response.headers["access-control-allow-headers"].lower()
    other = client.options(
        FEEDBACK, headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"}
    )
    assert "access-control-allow-origin" not in other.headers


# --- database failures ---------------------------------------------------------------------


def test_closed_port_gives_503_with_each_endpoints_message(
    client, use_settings, test_database: Settings, closed_port: int
) -> None:
    use_settings(test_database.with_host("127.0.0.1").with_port(closed_port))
    for path in PATHS:
        started = time.perf_counter()
        response = client.get(path)
        assert time.perf_counter() - started < 9
        _assert_error(response, 503, MESSAGES[path])


def test_the_same_app_recovers_without_a_restart(
    client, db, use_settings, test_database: Settings, closed_port: int
) -> None:
    insert_rows(db, [("A", "a", "c", 4, T)])
    use_settings(test_database.with_host("127.0.0.1").with_port(closed_port))
    _assert_error(client.get(OVERALL), 503, MESSAGES[OVERALL])
    use_settings(test_database)
    response = client.get(OVERALL)
    assert response.status_code == 200
    assert response.json() == {"average_rating": "4.0", "total_count": 1}


def test_wrong_password_gives_503(client, use_settings, test_database: Settings) -> None:
    use_settings(test_database.with_password("wrong-" + secrets.token_hex(8)))
    _assert_error(client.get(OVERALL), 503, MESSAGES[OVERALL])


def test_missing_table_gives_500_with_each_endpoints_message(
    client, db, test_database: Settings
) -> None:
    with db.cursor() as cursor:
        cursor.execute("DROP TABLE feedback")
    try:
        for path in PATHS:
            _assert_error(client.get(path), 500, MESSAGES[path])
    finally:
        recreate_table(test_database)


def test_silent_server_answers_503_in_under_9_seconds(
    client, use_settings, test_settings: Settings
) -> None:
    with SilentServer() as stub:
        use_settings(test_settings.with_host("127.0.0.1").with_port(stub.port))
        started = time.perf_counter()
        response = client.get(OVERALL)
        elapsed = time.perf_counter() - started
    assert stub.reached == "accepted"
    assert stub.bytes_sent == 0
    _assert_error(response, 503, MESSAGES[OVERALL])
    assert elapsed < 9


def test_stalled_query_answers_503_in_under_9_seconds(
    client, use_settings, test_settings: Settings
) -> None:
    with StallingServer() as stub:
        use_settings(test_settings.with_host("127.0.0.1").with_port(stub.port))
        started = time.perf_counter()
        response = client.get(OVERALL)
        elapsed = time.perf_counter() - started
    assert stub.reached == "select_received"
    _assert_error(response, 503, MESSAGES[OVERALL])
    assert elapsed < 9


def test_lock_wait_answers_503_after_the_2_second_limit(
    client, db, test_database: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="analytics_api")
    holder = connect(test_database, database=test_database.mysql_database)
    try:
        with holder.cursor() as cursor:
            cursor.execute("LOCK TABLES feedback WRITE")
        started = time.perf_counter()
        response = client.get(OVERALL)
        elapsed = time.perf_counter() - started
    finally:
        try:
            with holder.cursor() as cursor:
                cursor.execute("UNLOCK TABLES")
        finally:
            holder.close()
    _assert_error(response, 503, MESSAGES[OVERALL])
    assert 1.5 <= elapsed < 3, f"took {elapsed:.3f} s"
    lines = [r.getMessage() for r in caplog.records if r.name == "analytics_api"]
    assert lines == ["GET /api/analytics/overall -> 503 OperationalError code=1205"]


# --- logs ----------------------------------------------------------------------------------


def _logged(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [record for record in caplog.records if record.name == "analytics_api"]


def test_server_error_logs_hold_class_and_code_but_no_values_or_message_text(
    client,
    db,
    use_settings,
    test_database: Settings,
    closed_port: int,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="analytics_api")
    insert_rows(db, [("Secret Product Name", "secret", "my private comment text", 3, T)])
    use_settings(test_database.with_password("wrong-" + secrets.token_hex(8)))
    assert client.get(FEEDBACK).status_code == 503
    use_settings(test_database.with_host("127.0.0.1").with_port(closed_port))
    assert client.get(PRODUCTS).status_code == 503
    use_settings(test_database)
    with db.cursor() as cursor:
        cursor.execute("DROP TABLE feedback")
    try:
        assert client.get(OVERALL).status_code == 500
    finally:
        recreate_table(test_database)
    app.dependency_overrides[get_settings] = _raising_settings
    assert client.get(OVERALL).status_code == 500

    records = _logged(caplog)
    assert [(r.levelno, r.getMessage()) for r in records] == [
        (logging.ERROR, "GET /api/analytics/feedback -> 503 OperationalError code=1045"),
        (logging.ERROR, "GET /api/analytics/products -> 503 OperationalError code=2003"),
        (logging.ERROR, "GET /api/analytics/overall -> 500 ProgrammingError code=1146"),
        (logging.ERROR, "GET /api/analytics/overall -> 500 RuntimeError code=none"),
    ]
    text = "\n".join(r.getMessage() for r in records)
    for value in ("Secret Product Name", "my private comment text", "seed@example.com"):
        assert value not in text
    for message_text in ("Access denied", "doesn't exist", "Can't connect", "forced failure"):
        assert message_text not in text
    for detail in (test_database.mysql_password, test_database.mysql_user):
        assert detail not in text
    assert test_database.mysql_database not in text


def test_a_4xx_writes_one_info_line_without_values(client, caplog) -> None:
    caplog.set_level(logging.INFO, logger="analytics_api")
    client.get(FEEDBACK + "?filter=secret-filter-value")
    records = _logged(caplog)
    assert [(r.levelno, r.getMessage()) for r in records] == [
        (logging.INFO, "GET /api/analytics/feedback -> 400")
    ]
