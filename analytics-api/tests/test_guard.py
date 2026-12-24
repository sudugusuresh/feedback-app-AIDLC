"""Tests of the "_test" database guard and the test-table setup (BR6.4, NFR4.4, WF7).

The guard tests replace ``pymysql.connect`` with a recorder, so they prove that a refused
name stops the run before any connection is opened. The settings are made-up placeholders.
The last test is an integration test: it checks the recreated table against C3.
"""

from __future__ import annotations

import pymysql
import pytest

from app.settings import Settings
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
    pytest.param("placeholder_TEST", "placeholder_test", "different database", id="case-only"),
    pytest.param("placeholder_db", None, "is not set", id="not-set"),
]


@pytest.mark.parametrize(("main", "test", "reason"), UNSAFE)
def test_session_start_stops_an_unsafe_name_before_any_connection(
    monkeypatch: pytest.MonkeyPatch,
    connect_calls: list[tuple],
    main: str,
    test: str | None,
    reason: str,
) -> None:
    assert reason in (conftest.unsafe_test_database_reason(_settings(main, test)) or "")
    monkeypatch.setattr(conftest, "load_settings", lambda: _settings(main, test))
    with pytest.raises(pytest.exit.Exception) as stopped:
        conftest.pytest_sessionstart(session=None)  # type: ignore[arg-type]
    assert stopped.value.returncode == 4
    assert "before touching any database" in stopped.value.msg
    assert reason in stopped.value.msg
    assert "placeholder-secret-value" not in stopped.value.msg
    assert connect_calls == []


def test_a_valid_name_passes_without_connecting(
    monkeypatch: pytest.MonkeyPatch, connect_calls: list[tuple]
) -> None:
    safe = _settings("placeholder_db", "placeholder_u3_test")
    assert conftest.unsafe_test_database_reason(safe) is None
    monkeypatch.setattr(conftest, "load_settings", lambda: safe)
    conftest.pytest_sessionstart(session=None)  # type: ignore[arg-type]
    assert connect_calls == []


def test_use_settings_refuses_a_copy_whose_database_fails_the_guard(
    use_settings, test_settings: Settings, base_settings: Settings
) -> None:
    for name in (
        base_settings.mysql_database,
        base_settings.mysql_database.upper(),
        "placeholder_not_a_test_db",
    ):
        with pytest.raises(AssertionError, match="use_settings refused"):
            use_settings(test_settings.with_database(name))


def test_the_recreated_table_has_the_c3_columns(db) -> None:
    with db.cursor() as cursor:
        cursor.execute(
            "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'feedback' "
            "ORDER BY ORDINAL_POSITION"
        )
        columns = [(name, str(kind).lower(), nullable) for name, kind, nullable in cursor]
    assert columns == [
        ("id", "bigint unsigned", "NO"),
        ("product", "varchar(100)", "NO"),
        ("product_key", "varchar(300)", "NO"),
        ("email", "varchar(254)", "NO"),
        ("comment", "varchar(1000)", "NO"),
        ("rating", "tinyint", "NO"),
        ("created_at", "datetime(6)", "NO"),
    ]
    assert conftest.count_rows(db) == 0
