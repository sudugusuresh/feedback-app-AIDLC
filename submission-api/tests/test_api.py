"""API tests (integration, against the _test database): C1, C5, BR1 to BR6.3, NFR2, NFR6,
NFR9. Settings and the clock are replaced through ``app.dependency_overrides``."""

from __future__ import annotations

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.main import app, get_clock, get_settings
from app.settings import Settings
from tests.conftest import FIXED_NOW, connect, count_rows

ALLOWED_ORIGIN = "http://localhost:3000"
VALID = {
    "product": "  Phone   X  ",
    "email": "ravi@example.com",
    "comment": " Great battery ",
    "rating": 5,
}
NOT_SAVED = {"message": "Feedback could not be saved, try again later.", "errors": []}
BODY_NOT_OBJECT = {"message": "The request body must be a JSON object.", "errors": []}


def _use_settings(settings: Settings) -> None:
    app.dependency_overrides[get_settings] = lambda: settings


def _assert_error_shape(response) -> None:
    body = response.json()
    assert set(body) == {"message", "errors"}
    assert isinstance(body["message"], str) and body["message"]
    for entry in body["errors"]:
        assert set(entry) == {"field", "message"}


@pytest.fixture
def origin_settings(test_database: Settings) -> Settings:
    assert ALLOWED_ORIGIN in test_database.cors_origins, "tests expect the local UI origin"
    return test_database


# --- success -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "content_type", ["application/json", "application/json; charset=utf-8", "Application/JSON"]
)
def test_valid_submission_is_saved_and_answered_201(client, db, content_type: str) -> None:
    import json

    body = dict(VALID, id=999, created_at="2001-01-01T00:00:00Z", foo="bar")
    response = client.post(
        "/api/feedback", content=json.dumps(body), headers={"Content-Type": content_type}
    )
    assert response.status_code == 201
    assert response.json() == {"message": "Feedback submitted"}
    with db.cursor() as cursor:
        cursor.execute(
            "SELECT id, product, product_key, email, comment, rating, created_at FROM feedback"
        )
        rows = cursor.fetchall()
    assert len(rows) == 1
    row_id, product, key, email, comment, rating, created_at = rows[0]
    assert row_id != 999  # the client's id is ignored
    assert (product, key, email, comment, rating) == (
        "Phone   X",
        "phone x",
        "ravi@example.com",
        "Great battery",
        5,
    )
    assert created_at == FIXED_NOW.replace(tzinfo=None)  # not the client's created_at


def test_repeated_key_keeps_the_last_value(client, db) -> None:
    raw = b'{"product":"P","email":"a@b.co","comment":"c","rating":9,"rating":2}'
    response = client.post(
        "/api/feedback", content=raw, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 201
    assert count_rows(db, "WHERE rating = %s", 2) == 1


# --- refused requests ----------------------------------------------------------------------


def test_empty_object_gives_422_with_all_field_errors(client, db) -> None:
    response = client.post("/api/feedback", json={})
    assert response.status_code == 422
    assert response.json() == {
        "message": "Some fields need fixing.",
        "errors": [
            {"field": "product", "message": "Product is required."},
            {"field": "email", "message": "Email is required."},
            {"field": "comment", "message": "Comment is required."},
            {"field": "rating", "message": "Choose a rating from 1 to 5."},
        ],
    }
    assert count_rows(db) == 0


def test_text_plain_is_refused_and_nothing_is_saved(client, db) -> None:
    import json

    response = client.post(
        "/api/feedback", content=json.dumps(VALID), headers={"Content-Type": "text/plain"}
    )
    assert response.status_code == 422
    assert response.json() == BODY_NOT_OBJECT
    assert count_rows(db) == 0


@pytest.mark.parametrize("raw", [b"", b"not json", b"[1, 2]", b'"text"', b"null"])
def test_a_body_that_is_not_one_json_object_gives_422(client, db, raw: bytes) -> None:
    response = client.post(
        "/api/feedback", content=raw, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json() == BODY_NOT_OBJECT
    assert count_rows(db) == 0


_VALID_RAW = '{"product":"P","email":"a@b.co","comment":"c","rating":3}'


@pytest.mark.parametrize(
    "raw",
    [
        b'{"product":"c\\ud800","email":"a@b.co","comment":"c","rating":3}',
        b'{"product":"P","email":"a\\udfff@b.co","comment":"c","rating":3}',
        b'{"product":"P","email":"a@b.co","comment":"c\\ud800","rating":3}',
        b'{"product":"P","email":"a@b.co","comment":"c","rating":3,"note":"\\ud800"}',
        b'{"rating": NaN}',
        b'{"product":"P","email":"a@b.co","comment":"c","rating":Infinity}',
        b'{"product":"P","email":"a@b.co","comment":"c","rating":-Infinity}',
        _VALID_RAW.encode("utf-16"),
        _VALID_RAW.encode("utf-32"),
        b'{"product":"caf\xe9","email":"a@b.co","comment":"c","rating":3}',
    ],
    ids=[
        "surrogate-product",
        "surrogate-email",
        "surrogate-comment",
        "surrogate-other",
        "nan",
        "infinity",
        "minus-infinity",
        "utf-16",
        "utf-32",
        "latin-1",
    ],
)
def test_an_unreadable_body_gets_the_invalid_json_answer(client, db, raw: bytes) -> None:
    response = client.post(
        "/api/feedback", content=raw, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json() == BODY_NOT_OBJECT
    assert count_rows(db) == 0


def test_a_very_long_rating_number_gets_the_rating_message(client, db) -> None:
    raw = _VALID_RAW.replace('"rating":3', '"rating":' + "5" * 5000).encode()
    response = client.post(
        "/api/feedback", content=raw, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json() == {
        "message": "Some fields need fixing.",
        "errors": [{"field": "rating", "message": "Choose a rating from 1 to 5."}],
    }
    assert count_rows(db) == 0


def test_a_utf8_byte_order_mark_body_is_still_accepted(client, db) -> None:
    raw = b"\xef\xbb\xbf" + _VALID_RAW.encode()
    response = client.post(
        "/api/feedback", content=raw, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 201
    assert count_rows(db) == 1


def test_invalid_fields_are_reported_and_nothing_is_saved(client, db) -> None:
    body = {"product": "ravi@site123.com", "email": "bob@", "comment": "ok", "rating": 4.0}
    response = client.post("/api/feedback", json=body)
    assert response.status_code == 422
    assert response.json()["errors"] == [
        {"field": "product", "message": "Please remove the email address from this field."},
        {"field": "email", "message": "Enter an email address like name@example.com."},
        {"field": "rating", "message": "Choose a rating from 1 to 5."},
    ]
    assert count_rows(db) == 0


def test_routes_other_methods_and_paths(client) -> None:
    get = client.get("/api/feedback")
    assert get.status_code == 405
    assert "POST" in get.headers.get("allow", "")
    slash = client.post("/api/feedback/", json=VALID, follow_redirects=False)
    assert slash.status_code == 404  # never a redirect
    assert "location" not in slash.headers
    for path in ("/api/feedbacks", "/", "/docs", "/openapi.json"):
        assert client.get(path).status_code == 404
    for response in (get, slash):
        _assert_error_shape(response)
        assert response.json()["errors"] == []


# --- the error shape on every status --------------------------------------------------------


def test_every_error_answer_is_exactly_message_and_errors(
    client, db, unreachable_settings: Settings, test_database: Settings
) -> None:
    answers = [
        client.get("/api/feedback"),
        client.post("/api/nothing", json={}),
        client.post("/api/feedback", json={"rating": "3"}),
        client.post("/api/feedback", content=b"[]", headers={"Content-Type": "application/json"}),
    ]
    _use_settings(unreachable_settings)
    answers.append(client.post("/api/feedback", json=VALID))
    _use_settings(test_database)
    with db.cursor() as cursor:
        cursor.execute("DROP TABLE feedback")
    answers.append(client.post("/api/feedback", json=VALID))
    assert [answer.status_code for answer in answers] == [405, 404, 422, 422, 503, 500]
    for answer in answers:
        _assert_error_shape(answer)
    assert answers[4].json() == NOT_SAVED
    assert answers[5].json() == NOT_SAVED


# --- CORS ----------------------------------------------------------------------------------


def _raising_clock():
    raise RuntimeError("forced failure inside the route")


def test_allowed_origin_gets_cors_headers_on_201_422_and_500(client, db, origin_settings) -> None:
    headers = {"Origin": ALLOWED_ORIGIN}
    created = client.post("/api/feedback", json=VALID, headers=headers)
    refused = client.post("/api/feedback", json={}, headers=headers)
    app.dependency_overrides[get_clock] = lambda: _raising_clock
    failed = client.post("/api/feedback", json=VALID, headers=headers)
    assert [created.status_code, refused.status_code, failed.status_code] == [201, 422, 500]
    assert failed.json() == NOT_SAVED
    for response in (created, refused, failed):
        assert response.headers.get("access-control-allow-origin") == ALLOWED_ORIGIN
        assert "access-control-allow-credentials" not in response.headers


def test_unknown_origin_gets_no_cors_header(client, db) -> None:
    response = client.post("/api/feedback", json=VALID, headers={"Origin": "http://evil.example"})
    assert response.status_code == 201
    assert "access-control-allow-origin" not in response.headers


def test_preflight_from_the_allowed_origin_succeeds(client, origin_settings) -> None:
    response = client.options(
        "/api/feedback",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert "POST" in response.headers["access-control-allow-methods"]
    assert "content-type" in response.headers["access-control-allow-headers"].lower()
    other = client.options(
        "/api/feedback",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in other.headers


# --- database failures ---------------------------------------------------------------------


def test_closed_port_gives_503_then_the_same_app_recovers(
    client, db, unreachable_settings: Settings, test_database: Settings
) -> None:
    _use_settings(unreachable_settings)
    started = time.monotonic()
    down = client.post("/api/feedback", json=VALID)
    assert time.monotonic() - started < 8
    assert down.status_code == 503
    assert down.json() == NOT_SAVED
    _use_settings(test_database)
    up = client.post("/api/feedback", json=VALID)
    assert up.status_code == 201
    assert count_rows(db) == 1


def test_wrong_password_gives_503(client, db, test_database: Settings) -> None:
    _use_settings(test_database.with_password(test_database.mysql_password + "-wrong"))
    response = client.post("/api/feedback", json=VALID)
    assert response.status_code == 503
    assert response.json() == NOT_SAVED
    assert count_rows(db) == 0


# --- performance ---------------------------------------------------------------------------


def test_4xx_answers_take_under_100_ms_while_the_database_is_unreachable(
    client, unreachable_settings: Settings
) -> None:
    _use_settings(unreachable_settings)
    client.post("/api/feedback", json={})  # warm up the client once
    requests = [
        lambda: client.get("/api/unknown"),
        lambda: client.get("/api/feedback"),
        lambda: client.post("/api/feedback", json={}),
        lambda: client.post("/api/feedback", json=dict(VALID, rating=0)),
    ]
    for send in requests:
        started = time.monotonic()
        response = send()
        elapsed = time.monotonic() - started
        assert 400 <= response.status_code < 500
        assert elapsed < 0.1, f"{response.status_code} took {elapsed:.3f} s"


def test_a_request_is_answered_within_1_s_while_another_is_stalled_on_a_lock(
    client, db, test_database: Settings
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

    lock_thread = threading.Thread(target=hold_lock)
    lock_thread.start()
    assert locked.wait(5)
    comment = "stalled by a lock"
    with ThreadPoolExecutor(max_workers=1) as pool:
        started = time.monotonic()
        stalled = pool.submit(client.post, "/api/feedback", json=dict(VALID, comment=comment))
        time.sleep(0.3)  # let the stalled request reach the insert
        assert not stalled.done()
        quick_started = time.monotonic()
        quick = client.post("/api/feedback", json={})
        quick_elapsed = time.monotonic() - quick_started
        stalled_response = stalled.result(timeout=10)
        stalled_elapsed = time.monotonic() - started
    lock_thread.join()
    assert quick.status_code == 422
    assert quick_elapsed < 1, f"second request took {quick_elapsed:.3f} s"
    assert stalled_response.status_code == 503
    assert stalled_elapsed < 8
    assert count_rows(db, "WHERE comment = %s", comment) == 0


def test_five_parallel_posts_give_five_rows(client, db) -> None:
    with ThreadPoolExecutor(max_workers=5) as pool:
        bodies = [dict(VALID, comment=f"parallel {index}") for index in range(5)]
        responses = list(pool.map(lambda body: client.post("/api/feedback", json=body), bodies))
    assert [response.status_code for response in responses] == [201] * 5
    assert count_rows(db) == 5


def test_one_post_with_10000_rows_seeded_takes_under_1_s(client, db) -> None:
    created_at = FIXED_NOW.replace(tzinfo=None)
    rows = [
        (
            f"Product {i % 50}",
            f"product {i % 50}",
            "seed@example.com",
            f"seed {i}",
            i % 5 + 1,
            created_at,
        )
        for i in range(10_000)
    ]
    with db.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO feedback (product, product_key, email, comment, rating, created_at) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            rows,
        )
    assert count_rows(db) == 10_000
    started = time.monotonic()
    response = client.post("/api/feedback", json=VALID)
    elapsed = time.monotonic() - started
    assert response.status_code == 201
    assert elapsed < 1, f"POST took {elapsed:.3f} s"
    assert count_rows(db) == 10_001


# --- logs ----------------------------------------------------------------------------------


SECRET_VALUES = {
    "product": "Secret Product Name",
    "email": "known.person@example.org",
    "comment": "my private comment text",
    "rating": 3,
}


def _logged(caplog) -> str:
    return "\n".join(record.getMessage() for record in caplog.records)


def test_server_error_logs_hold_class_and_code_but_no_values_or_message_text(
    client, db, caplog, test_database: Settings, unreachable_settings: Settings
) -> None:
    caplog.set_level(logging.INFO, logger="submission_api")

    _use_settings(test_database.with_password(test_database.mysql_password + "-wrong"))
    assert client.post("/api/feedback", json=SECRET_VALUES).status_code == 503
    _use_settings(unreachable_settings)
    assert client.post("/api/feedback", json=SECRET_VALUES).status_code == 503
    _use_settings(test_database)
    with db.cursor() as cursor:
        cursor.execute("DROP TABLE feedback")
    assert client.post("/api/feedback", json=SECRET_VALUES).status_code == 500
    # The clock is read after connecting and before the insert, so it fails first.
    app.dependency_overrides[get_clock] = lambda: _raising_clock
    assert client.post("/api/feedback", json=SECRET_VALUES).status_code == 500

    text = _logged(caplog)
    assert "POST /api/feedback 503 OperationalError code=1045" in text
    assert "POST /api/feedback 503 OperationalError code=2003" in text
    assert "POST /api/feedback 500 ProgrammingError code=1146" in text
    assert "POST /api/feedback 500 RuntimeError code=none" in text
    for value in ("Secret Product Name", "known.person@example.org", "my private comment text"):
        assert value not in text
    for message_text in ("Access denied", "doesn't exist", "Can't connect", "forced failure"):
        assert message_text not in text
    assert test_database.mysql_password not in text
    assert test_database.mysql_user not in text


def test_4xx_writes_at_most_one_info_line_without_values(client, caplog) -> None:
    caplog.set_level(logging.INFO, logger="submission_api")
    client.post("/api/feedback", json=dict(SECRET_VALUES, rating=9))
    lines = [record for record in caplog.records if record.name == "submission_api"]
    assert len(lines) == 1
    assert lines[0].levelno == logging.INFO
    assert lines[0].getMessage() == "POST /api/feedback 422"
