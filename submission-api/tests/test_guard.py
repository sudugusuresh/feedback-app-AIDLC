"""Tests of the "_test" database guard in conftest.py (unit, no database): BR6.4, NFR4.4.

Every test replaces ``pymysql.connect`` with a recorder, so it proves that a refused name
stops the run before any connection is opened, and the real database is never touched.
The settings below are made-up placeholders.
"""

from __future__ import annotations

import pymysql
import pytest

from app.settings import Settings, SettingsError
from tests import conftest


def _settings(main: str, test: str | None) -> Settings:
    return Settings(
        mysql_host="db.invalid",
        mysql_port=3307,
        mysql_user="placeholder_user",
        mysql_password="placeholder-secret-value",
        mysql_database=main,
        cors_origins=("http://localhost:3000",),
        mysql_test_database=test,
    )


@pytest.fixture
def connect_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    """Record every pymysql.connect call instead of opening a connection."""
    calls: list[tuple] = []

    def fake_connect(*args: object, **kwargs: object) -> None:
        calls.append((args, kwargs))
        raise AssertionError("the guard must not open a database connection")

    monkeypatch.setattr(pymysql, "connect", fake_connect)
    return calls


UNSAFE = [
    pytest.param("placeholder_db", "placeholder_db_copy", "must end in _test", id="no-_test"),
    pytest.param("placeholder_test", "placeholder_test", "different database", id="same-name"),
    pytest.param("placeholder_TEST", "placeholder_test", "different database", id="same-ci"),
    pytest.param("placeholder_db", "placeholder_db_TEST", "must end in _test", id="upper"),
    pytest.param("placeholder_db", None, "is not set", id="not-set"),
]


@pytest.mark.parametrize(("main", "test", "reason"), UNSAFE)
def test_an_unsafe_test_database_name_is_refused(
    connect_calls: list[tuple], main: str, test: str | None, reason: str
) -> None:
    problem = conftest.unsafe_test_database_reason(_settings(main, test))
    assert problem is not None and reason in problem
    assert connect_calls == []


def test_a_safe_test_database_name_is_accepted(connect_calls: list[tuple]) -> None:
    assert conftest.unsafe_test_database_reason(_settings("placeholder_db", "other_test")) is None
    assert conftest.session_stop_message(lambda: _settings("placeholder_db", "other_test")) is None
    assert connect_calls == []


@pytest.mark.parametrize(("main", "test", "reason"), UNSAFE)
def test_session_start_stops_the_run_before_any_connection(
    monkeypatch: pytest.MonkeyPatch,
    connect_calls: list[tuple],
    main: str,
    test: str | None,
    reason: str,
) -> None:
    monkeypatch.setattr(conftest, "load_settings", lambda: _settings(main, test))
    with pytest.raises(pytest.exit.Exception) as stopped:
        conftest.pytest_sessionstart(session=None)  # type: ignore[arg-type]
    assert stopped.value.returncode == 4
    assert "before touching any database" in stopped.value.msg
    assert reason in stopped.value.msg
    assert "placeholder-secret-value" not in stopped.value.msg
    assert connect_calls == []


def test_session_start_stops_when_settings_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch, connect_calls: list[tuple]
) -> None:
    def broken_loader() -> Settings:
        raise SettingsError("Missing setting MYSQL_TEST_PLACEHOLDER. Add it to .env.")

    monkeypatch.setattr(conftest, "load_settings", broken_loader)
    with pytest.raises(pytest.exit.Exception) as stopped:
        conftest.pytest_sessionstart(session=None)  # type: ignore[arg-type]
    assert stopped.value.returncode == 4
    assert "MYSQL_TEST_PLACEHOLDER" in stopped.value.msg
    assert connect_calls == []


def test_session_start_lets_a_safe_run_continue_without_connecting(
    monkeypatch: pytest.MonkeyPatch, connect_calls: list[tuple]
) -> None:
    monkeypatch.setattr(conftest, "load_settings", lambda: _settings("placeholder_db", "x_test"))
    conftest.pytest_sessionstart(session=None)  # type: ignore[arg-type]
    assert connect_calls == []
