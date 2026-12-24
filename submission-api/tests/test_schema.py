"""Schema tests (integration, against the _test database): contract C3, BR6.1, NFR9.6, C4."""

from __future__ import annotations

import json

import pymysql
import pytest

from app import create_schema
from app.settings import Settings
from tests.conftest import EXAMPLES_DIR, FIXED_NOW, count_rows

EXPECTED_COLUMNS = {
    # name: (column type, extra must contain)
    "id": ("bigint unsigned", "auto_increment"),
    "product": ("varchar(100)", ""),
    "product_key": ("varchar(300)", ""),
    "email": ("varchar(254)", ""),
    "comment": ("varchar(1000)", ""),
    "rating": ("tinyint", ""),
    "created_at": ("datetime(6)", ""),
}

EXAMPLE_FILES = ("email-in-text.json", "length.json", "trimming.json", "email-format.json")


def _insert(connection, rating: int = 3) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO feedback (product, product_key, email, comment, rating, created_at) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (
                "Phone X",
                "phone x",
                "ravi@example.com",
                "Good",
                rating,
                FIXED_NOW.replace(tzinfo=None),
            ),
        )


def test_table_has_exactly_the_c3_columns(db, test_database: Settings) -> None:
    with db.cursor() as cursor:
        cursor.execute(
            "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, EXTRA, COLUMN_KEY "
            "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'feedback' "
            "ORDER BY ORDINAL_POSITION",
            (test_database.mysql_database,),
        )
        rows = cursor.fetchall()
    found = {row[0]: row for row in rows}
    assert [row[0] for row in rows] == list(EXPECTED_COLUMNS)
    for name, (column_type, extra) in EXPECTED_COLUMNS.items():
        assert found[name][1].lower() == column_type, name
        assert found[name][2] == "NO", f"{name} must be NOT NULL"
        assert extra in found[name][3].lower(), name
    assert found["id"][4] == "PRI"


def test_product_key_is_binary_collated_and_indexed(db, test_database: Settings) -> None:
    with db.cursor() as cursor:
        cursor.execute(
            "SELECT COLLATION_NAME FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'feedback' AND COLUMN_NAME = 'product_key'",
            (test_database.mysql_database,),
        )
        assert cursor.fetchone()[0] == "utf8mb4_bin"
        cursor.execute(
            "SELECT INDEX_NAME FROM information_schema.STATISTICS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'feedback' AND COLUMN_NAME = 'product_key'",
            (test_database.mysql_database,),
        )
        assert [row[0] for row in cursor.fetchall()] == ["idx_feedback_product_key"]
        cursor.execute(
            "SELECT TABLE_COLLATION FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'feedback'",
            (test_database.mysql_database,),
        )
        assert cursor.fetchone()[0].startswith("utf8mb4")


@pytest.mark.parametrize("rating", [0, 6])
def test_rating_check_refuses_values_outside_1_to_5(db, rating: int) -> None:
    with pytest.raises(pymysql.MySQLError) as caught:
        _insert(db, rating=rating)
    assert caught.value.args[0] == 3819  # check constraint violated
    assert count_rows(db) == 0


def test_rating_check_accepts_1_and_5(db) -> None:
    _insert(db, rating=1)
    _insert(db, rating=5)
    assert count_rows(db) == 2


def test_create_schema_twice_keeps_existing_rows(db, test_database: Settings) -> None:
    _insert(db)
    _insert(db)
    create_schema.create_schema(test_database)
    create_schema.create_schema(test_database)
    assert count_rows(db) == 2


def test_create_schema_command_reports_unreachable_database_without_secrets(
    monkeypatch, capsys, closed_port: int, base_settings: Settings
) -> None:
    monkeypatch.setenv("MYSQL_HOST", "127.0.0.1")
    monkeypatch.setenv("MYSQL_PORT", str(closed_port))
    assert create_schema.main() == 1
    captured = capsys.readouterr()
    assert "create-schema failed" in captured.err
    assert "code=2003" in captured.err
    assert base_settings.mysql_password not in captured.err + captured.out
    assert base_settings.mysql_user not in captured.err + captured.out


def test_create_schema_command_names_a_missing_setting(monkeypatch, capsys) -> None:
    monkeypatch.setenv("MYSQL_HOST", "")
    assert create_schema.main() == 2
    assert "MYSQL_HOST" in capsys.readouterr().err


def test_schema_file_holds_one_create_if_not_exists_statement() -> None:
    statements = create_schema.read_schema_statements()
    assert len(statements) == 1
    assert statements[0].startswith("CREATE TABLE IF NOT EXISTS feedback")
    assert "DROP" not in statements[0].upper()


@pytest.mark.parametrize("file_name", EXAMPLE_FILES)
def test_every_example_file_follows_the_c4_format(file_name: str) -> None:
    examples = json.loads((EXAMPLES_DIR / file_name).read_text(encoding="utf-8"))
    assert isinstance(examples, list) and examples
    for example in examples:
        assert set(example) <= {"input", "expected", "reason", "field"}, example
        assert isinstance(example["input"], str)
        assert example["expected"] in ("accept", "reject")
        assert isinstance(example["reason"], str) and example["reason"]
        if "field" in example:
            assert example["field"] in ("product", "email", "comment")
    if file_name == "length.json":
        assert all("field" in example for example in examples)
    if file_name == "email-format.json":
        assert all(example.get("field", "email") == "email" for example in examples)
