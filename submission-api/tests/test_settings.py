"""Settings tests (unit, no database): BR6.2, NFR1.3, NFR2.1. Values are made-up placeholders."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.settings import SettingsError, load_settings, parse_cors_origins

PLACEHOLDERS = {
    "MYSQL_HOST": "db.invalid",
    "MYSQL_PORT": "3307",
    "MYSQL_USER": "placeholder_user",
    "MYSQL_PASSWORD": "placeholder-secret-value",
    "MYSQL_DATABASE": "placeholder_db",
    "CORS_ORIGINS": "http://localhost:3000",
}


def _env_file(tmp_path: Path, values: dict[str, str]) -> Path:
    path = tmp_path / ".env"
    path.write_text("".join(f"{key}={value}\n" for key, value in values.items()), encoding="utf-8")
    return path


def test_complete_settings_are_read_from_the_env_file(tmp_path: Path) -> None:
    values = dict(PLACEHOLDERS, MYSQL_TEST_DATABASE="placeholder_db_test")
    settings = load_settings(_env_file(tmp_path, values), environ={})
    assert settings.mysql_host == "db.invalid"
    assert settings.mysql_port == 3307
    assert settings.mysql_database == "placeholder_db"
    assert settings.mysql_test_database == "placeholder_db_test"
    assert settings.cors_origins == ("http://localhost:3000",)
    assert "placeholder-secret-value" not in repr(settings)


@pytest.mark.parametrize("name", list(PLACEHOLDERS))
def test_a_missing_setting_is_named_and_its_neighbours_values_are_not_shown(
    tmp_path: Path, name: str
) -> None:
    values = {key: value for key, value in PLACEHOLDERS.items() if key != name}
    with pytest.raises(SettingsError) as caught:
        load_settings(_env_file(tmp_path, values), environ={})
    assert name in str(caught.value)
    assert "placeholder-secret-value" not in str(caught.value)


def test_an_empty_setting_is_refused(tmp_path: Path) -> None:
    values = dict(PLACEHOLDERS, MYSQL_PASSWORD="   ")
    with pytest.raises(SettingsError, match="MYSQL_PASSWORD is empty"):
        load_settings(_env_file(tmp_path, values), environ={})


@pytest.mark.parametrize("origins", ["*", "http://localhost:3000,*", "http://*.example.com"])
def test_cors_origins_with_a_wildcard_are_refused(origins: str) -> None:
    with pytest.raises(SettingsError, match="CORS_ORIGINS"):
        parse_cors_origins(origins)


def test_cors_origins_that_name_no_origin_are_refused(tmp_path: Path) -> None:
    with pytest.raises(SettingsError, match="CORS_ORIGINS"):
        parse_cors_origins(" , ,")
    with pytest.raises(SettingsError, match="CORS_ORIGINS is empty"):
        load_settings(_env_file(tmp_path, dict(PLACEHOLDERS, CORS_ORIGINS="")), environ={})


def test_cors_origins_comma_list_is_parsed() -> None:
    assert parse_cors_origins(" http://localhost:3000 , http://127.0.0.1:3000,") == (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    )


def test_log_level_defaults_to_info_and_test_database_is_optional(tmp_path: Path) -> None:
    settings = load_settings(_env_file(tmp_path, PLACEHOLDERS), environ={})
    assert settings.log_level == "INFO"
    assert settings.mysql_test_database is None


def test_an_unknown_log_level_and_a_bad_port_are_refused(tmp_path: Path) -> None:
    with pytest.raises(SettingsError, match="LOG_LEVEL"):
        load_settings(_env_file(tmp_path, dict(PLACEHOLDERS, LOG_LEVEL="LOUD")), environ={})
    with pytest.raises(SettingsError, match="MYSQL_PORT"):
        load_settings(_env_file(tmp_path, dict(PLACEHOLDERS, MYSQL_PORT="abc")), environ={})


def test_environment_values_take_precedence_over_the_env_file(tmp_path: Path) -> None:
    settings = load_settings(
        _env_file(tmp_path, PLACEHOLDERS), environ={"MYSQL_PORT": "3310", "LOG_LEVEL": "debug"}
    )
    assert settings.mysql_port == 3310
    assert settings.log_level == "DEBUG"


@pytest.fixture
def project_env_dir() -> Iterator[Path]:
    """A scratch folder inside the project (git-ignored .pytest_cache), never the real .env."""
    folder = Path(__file__).resolve().parents[1] / ".pytest_cache" / "settings-env-test"
    folder.mkdir(parents=True, exist_ok=True)
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _write_lines(folder: Path, lines: list[str]) -> Path:
    path = folder / "placeholder.env"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _base_lines(password_line: str) -> list[str]:
    others = {key: value for key, value in PLACEHOLDERS.items() if key != "MYSQL_PASSWORD"}
    return [f"{key}={value}" for key, value in others.items()] + [password_line]


def test_dollar_brace_variables_in_the_env_file_are_not_expanded(project_env_dir: Path) -> None:
    lines = ["PLACEHOLDER_PART=expanded"] + _base_lines("MYSQL_PASSWORD=pre${PLACEHOLDER_PART}post")
    lines.append('MYSQL_USER="user-${PLACEHOLDER_PART}"')
    settings = load_settings(_write_lines(project_env_dir, lines), environ={})
    assert settings.mysql_password == "pre${PLACEHOLDER_PART}post"
    assert settings.mysql_user == "user-${PLACEHOLDER_PART}"


def test_dollar_brace_is_not_filled_from_the_process_environment(
    project_env_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PLACEHOLDER_FROM_ENV", "expanded")
    path = _write_lines(project_env_dir, _base_lines("MYSQL_PASSWORD=a${PLACEHOLDER_FROM_ENV}b"))
    assert load_settings(path, environ={}).mysql_password == "a${PLACEHOLDER_FROM_ENV}b"


def test_a_single_quoted_password_with_space_hash_is_kept_whole(project_env_dir: Path) -> None:
    path = _write_lines(project_env_dir, _base_lines("MYSQL_PASSWORD='fake pass #word ${X}'"))
    assert load_settings(path, environ={}).mysql_password == "fake pass #word ${X}"


def test_an_unquoted_password_is_cut_at_space_hash(project_env_dir: Path) -> None:
    """Why README.md asks for single quotes: unquoted, " #" starts a comment."""
    path = _write_lines(project_env_dir, _base_lines("MYSQL_PASSWORD=fakepass #word"))
    assert load_settings(path, environ={}).mysql_password == "fakepass"


def test_without_an_env_file_every_setting_comes_from_the_environment(tmp_path: Path) -> None:
    settings = load_settings(tmp_path / "missing.env", environ=PLACEHOLDERS)
    assert settings.mysql_user == "placeholder_user"
