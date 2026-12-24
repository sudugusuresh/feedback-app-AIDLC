"""Settings for the submission API, read from ``submission-api/.env`` and the environment.

Rules (BR6.2, NFR1.3, NFR2.1):
- every required setting must be present and non-empty, otherwise ``SettingsError`` names
  the setting, never its value;
- there are no built-in fallbacks for connection details;
- ``CORS_ORIGINS`` is a comma-separated list of exact origins; an empty list or any ``*``
  is refused.

Values from the process environment take precedence over values in the ``.env`` file.

The ``.env`` file is read with ``${...}`` variable expansion turned off, so every value is
taken exactly as written (a password holding ``${`` is never changed). Put a value that holds
spaces or ``#`` in single quotes, e.g. ``MYSQL_PASSWORD='your password here'``: an unquoted
value is cut at the first `` #``, which starts a comment.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

from dotenv import dotenv_values

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

REQUIRED_SETTINGS = (
    "MYSQL_HOST",
    "MYSQL_PORT",
    "MYSQL_USER",
    "MYSQL_PASSWORD",
    "MYSQL_DATABASE",
    "CORS_ORIGINS",
)

_LOG_LEVELS = ("CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG")


class SettingsError(ValueError):
    """A setting is missing or not usable. The message names the setting only."""


@dataclass(frozen=True)
class Settings:
    """Immutable settings. The password is kept out of ``repr`` so it never reaches a log."""

    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str = field(repr=False)
    mysql_database: str
    cors_origins: tuple[str, ...]
    mysql_test_database: str | None = None
    log_level: str = "INFO"

    def with_database(self, database: str) -> Settings:
        """Return a copy that connects to ``database`` instead of the main database."""
        return replace(self, mysql_database=database)

    def with_port(self, port: int) -> Settings:
        """Return a copy that connects to another port (used by failure tests)."""
        return replace(self, mysql_port=port)

    def with_password(self, password: str) -> Settings:
        """Return a copy with another password (used by failure tests)."""
        return replace(self, mysql_password=password)


def _read_raw(env_file: Path | None, environ: Mapping[str, str] | None) -> dict[str, str]:
    values: dict[str, str] = {}
    if env_file is not None and env_file.is_file():
        # interpolate=False: no ${...} expansion, so values are used exactly as written.
        for key, value in dotenv_values(env_file, interpolate=False).items():
            if value is not None:
                values[key] = value
    source = os.environ if environ is None else environ
    for key, value in source.items():
        values[key] = value
    return values


def _required(values: Mapping[str, str], name: str) -> str:
    value = values.get(name)
    if value is None:
        raise SettingsError(f"Missing setting {name}. Add it to submission-api/.env.")
    if not value.strip():
        raise SettingsError(f"Setting {name} is empty. Give it a value in submission-api/.env.")
    # A password is used exactly as written; every other setting is trimmed.
    return value if name == "MYSQL_PASSWORD" else value.strip()


def parse_cors_origins(raw: str) -> tuple[str, ...]:
    """Split the comma list into exact origins; refuse an empty list or a wildcard."""
    origins = tuple(part.strip() for part in raw.split(",") if part.strip())
    if not origins:
        raise SettingsError("Setting CORS_ORIGINS must name at least one origin.")
    if any("*" in origin for origin in origins):
        raise SettingsError("Setting CORS_ORIGINS must list exact origins; '*' is not allowed.")
    return origins


def load_settings(
    env_file: Path | None = ENV_FILE, environ: Mapping[str, str] | None = None
) -> Settings:
    """Read and check every setting.

    ``env_file`` defaults to ``submission-api/.env``; ``environ`` defaults to ``os.environ``.
    Both can be replaced in tests.
    """
    values = _read_raw(env_file, environ)
    raw = {name: _required(values, name) for name in REQUIRED_SETTINGS}

    try:
        port = int(raw["MYSQL_PORT"])
    except ValueError:
        raise SettingsError("Setting MYSQL_PORT must be a whole number.") from None
    if not 0 < port < 65536:
        raise SettingsError("Setting MYSQL_PORT must be between 1 and 65535.")

    test_database = (values.get("MYSQL_TEST_DATABASE") or "").strip() or None

    log_level = (values.get("LOG_LEVEL") or "").strip().upper() or "INFO"
    if log_level not in _LOG_LEVELS:
        raise SettingsError(f"Setting LOG_LEVEL must be one of {', '.join(_LOG_LEVELS)}.")

    return Settings(
        mysql_host=raw["MYSQL_HOST"],
        mysql_port=port,
        mysql_user=raw["MYSQL_USER"],
        mysql_password=raw["MYSQL_PASSWORD"],
        mysql_database=raw["MYSQL_DATABASE"],
        cors_origins=parse_cors_origins(raw["CORS_ORIGINS"]),
        mysql_test_database=test_database,
        log_level=log_level,
    )


def log_level_number(settings: Settings) -> int:
    """The ``logging`` level number for ``settings.log_level``."""
    return logging.getLevelNamesMapping()[settings.log_level]
