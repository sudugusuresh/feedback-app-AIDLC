"""Settings tests (unit; one subprocess start test): BR6.1, BR6.2, WF6, NFR1.3, NFR2.1,
NFR9.13, NFR9.14. Every value here is a made-up placeholder. Scratch files go to the
git-ignored ``analytics-api/.pytest_cache`` folder, never to the real ``.env``."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.settings import SettingsError, load_settings, parse_cors_origins

UNIT_DIR = Path(__file__).resolve().parents[1]
SECRET_LIKE = "known-secret-value-4711"

PLACEHOLDERS = {
    "MYSQL_HOST": "127.0.0.1",
    "MYSQL_PORT": "3307",
    "MYSQL_USER": "placeholder_user",
    "MYSQL_PASSWORD": SECRET_LIKE,
    "MYSQL_DATABASE": "placeholder_db",
    "CORS_ORIGINS": "http://localhost:3000",
}


@pytest.fixture
def scratch() -> Iterator[Path]:
    """A scratch folder inside the unit (git-ignored .pytest_cache)."""
    folder = UNIT_DIR / ".pytest_cache" / "settings-env-test"
    folder.mkdir(parents=True, exist_ok=True)
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _env_file(folder: Path, lines: list[str]) -> Path:
    path = folder / "placeholder.env"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _lines(values: dict[str, str]) -> list[str]:
    return [f"{key}={value}" for key, value in values.items()]


def test_complete_settings_are_read_and_the_password_is_not_in_repr(scratch: Path) -> None:
    values = dict(PLACEHOLDERS, MYSQL_TEST_DATABASE="placeholder_u3_test")
    settings = load_settings(_env_file(scratch, _lines(values)), environ={})
    assert (settings.mysql_host, settings.mysql_port) == ("127.0.0.1", 3307)
    assert settings.mysql_database == "placeholder_db"
    assert settings.mysql_test_database == "placeholder_u3_test"
    assert settings.cors_origins == ("http://localhost:3000",)
    assert SECRET_LIKE not in repr(settings)
    copy = settings.with_host("127.0.0.2").with_port(1).with_password("x").with_database("d")
    assert (copy.mysql_host, copy.mysql_port, copy.mysql_password, copy.mysql_database) == (
        "127.0.0.2",
        1,
        "x",
        "d",
    )
    assert settings.mysql_port == 3307  # the original is unchanged


@pytest.mark.parametrize("name", list(PLACEHOLDERS))
def test_a_missing_setting_is_named_and_no_value_is_shown(scratch: Path, name: str) -> None:
    values = {key: value for key, value in PLACEHOLDERS.items() if key != name}
    with pytest.raises(SettingsError) as caught:
        load_settings(_env_file(scratch, _lines(values)), environ={})
    assert str(caught.value).startswith(f"Setting {name} ")
    assert SECRET_LIKE not in str(caught.value)


def test_an_empty_setting_is_refused_but_an_empty_password_is_allowed(scratch: Path) -> None:
    with pytest.raises(SettingsError, match="Setting MYSQL_USER is empty"):
        load_settings(_env_file(scratch, _lines(dict(PLACEHOLDERS, MYSQL_USER="  "))), environ={})
    settings = load_settings(
        _env_file(scratch, _lines(dict(PLACEHOLDERS, MYSQL_PASSWORD=""))), environ={}
    )
    assert settings.mysql_password == ""


@pytest.mark.parametrize("port", ["port-4711-secret", "0", "65536", "-1", "3306.5"])
def test_a_bad_port_is_refused_without_echoing_its_value(scratch: Path, port: str) -> None:
    with pytest.raises(SettingsError) as caught:
        load_settings(_env_file(scratch, _lines(dict(PLACEHOLDERS, MYSQL_PORT=port))), environ={})
    assert str(caught.value).startswith("Setting MYSQL_PORT ")
    assert port not in str(caught.value)
    assert caught.value.__cause__ is None
    assert caught.value.__suppress_context__ is True or caught.value.__context__ is None


REFUSED_ORIGINS = [
    pytest.param("", id="empty"),
    pytest.param(" , ,", id="only-commas"),
    pytest.param("*", id="star"),
    pytest.param("http://localhost:3000,*", id="star-in-list"),
    pytest.param("http://localhost:3000/", id="trailing-slash"),
    pytest.param("http://localhost:3000/app", id="path"),
    pytest.param("localhost:3000", id="no-scheme"),
    pytest.param("ftp://localhost", id="wrong-scheme"),
    pytest.param("http://:3000", id="no-host"),
    pytest.param("http://localhost:abc", id="port-not-a-number"),
    pytest.param("http://localhost:99999", id="port-out-of-range"),
    pytest.param("http://user@localhost:3000", id="user-name"),
    pytest.param("http://localhost:3000?x=1", id="query"),
    pytest.param("http://localhost:3000#x", id="fragment"),
]


@pytest.mark.parametrize("origins", REFUSED_ORIGINS)
def test_a_bad_cors_origins_value_is_refused_without_showing_it(origins: str) -> None:
    with pytest.raises(SettingsError) as caught:
        parse_cors_origins(origins)
    message = str(caught.value)
    assert message.startswith("Setting CORS_ORIGINS ")
    for entry in (part.strip() for part in origins.split(",")):
        if entry and entry != "*":
            assert entry not in message
    assert caught.value.__cause__ is None


@pytest.mark.parametrize(
    ("origins", "expected"),
    [
        ("http://localhost:3000", ("http://localhost:3000",)),
        (
            "http://localhost:3000, http://127.0.0.1:3000",
            ("http://localhost:3000", "http://127.0.0.1:3000"),
        ),
    ],
)
def test_plain_origins_are_accepted(scratch: Path, origins: str, expected: tuple) -> None:
    path = _env_file(scratch, _lines(dict(PLACEHOLDERS, CORS_ORIGINS=origins)))
    assert load_settings(path, environ={}).cors_origins == expected


@pytest.mark.parametrize(
    ("raw", "expected"), [(None, "INFO"), ("", "INFO"), ("  debug ", "DEBUG"), ("Error", "ERROR")]
)
def test_log_level_is_trimmed_case_free_and_defaults_to_info(
    scratch: Path, raw: str | None, expected: str
) -> None:
    values = dict(PLACEHOLDERS) if raw is None else dict(PLACEHOLDERS, LOG_LEVEL=f"'{raw}'")
    assert load_settings(_env_file(scratch, _lines(values)), environ={}).log_level == expected


def test_an_unknown_log_level_is_refused_and_the_allowed_values_are_listed(scratch: Path) -> None:
    path = _env_file(scratch, _lines(dict(PLACEHOLDERS, LOG_LEVEL="LOUD")))
    with pytest.raises(SettingsError) as caught:
        load_settings(path, environ={})
    assert str(caught.value) == (
        "Setting LOG_LEVEL must be one of CRITICAL, ERROR, WARNING, INFO, DEBUG."
    )


def test_dollar_brace_values_are_kept_literally(
    scratch: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PLACEHOLDER_FROM_ENV", "expanded")
    lines = ["X=expanded"] + _lines(
        dict(PLACEHOLDERS, MYSQL_PASSWORD="'pre${X}post'", MYSQL_USER="u${PLACEHOLDER_FROM_ENV}")
    )
    settings = load_settings(_env_file(scratch, lines), environ={})
    assert settings.mysql_password == "pre${X}post"
    assert settings.mysql_user == "u${PLACEHOLDER_FROM_ENV}"


def test_environment_values_take_precedence_over_the_env_file(scratch: Path) -> None:
    settings = load_settings(
        _env_file(scratch, _lines(PLACEHOLDERS)),
        environ={"MYSQL_PORT": "3310", "LOG_LEVEL": "warning"},
    )
    assert settings.mysql_port == 3310
    assert settings.log_level == "WARNING"


REFUSED_STARTS = [
    pytest.param(
        {"CORS_ORIGINS": "http://known-secret-origin.invalid/path"}, "CORS_ORIGINS", id="cors"
    ),
    pytest.param({"MYSQL_PORT": "port-known-secret-99"}, "MYSQL_PORT", id="port"),
    pytest.param({"LOG_LEVEL": "LOUD-known-secret"}, "LOG_LEVEL", id="log-level"),
]


@pytest.mark.parametrize(("bad", "name"), REFUSED_STARTS)
def test_a_refused_start_names_the_setting_and_shows_no_value(
    bad: dict[str, str], name: str
) -> None:
    """Start the real app with uvicorn in a subprocess (NFR9.13). Environment values win
    over analytics-api/.env, so the placeholders below replace every real value."""
    env = {**os.environ, **PLACEHOLDERS, **bad}
    result = subprocess.run(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "0"],
        cwd=UNIT_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    output = result.stdout + result.stderr
    last_line = output.strip().splitlines()[-1]
    assert result.returncode != 0
    assert last_line.startswith(f"app.settings.SettingsError: Setting {name} ")
    for value in [SECRET_LIKE, *bad.values()]:
        assert value not in output
