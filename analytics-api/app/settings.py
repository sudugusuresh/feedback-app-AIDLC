"""Settings for the analytics API, read from ``analytics-api/.env`` and the environment.

Rules (BR6.1, BR6.2, WF6, NFR1.3, NFR2.1, NFR9.13, NFR9.14):
- every required setting must be present; every one except the password must also be
  non-empty. Otherwise ``SettingsError`` names the setting, never its value;
- there are no built-in fallbacks for connection details;
- ``CORS_ORIGINS`` is a comma-separated list of exact, plain origins (scheme, host and an
  optional port; no user, path, query, fragment or ``*``). An empty list is refused;
- ``LOG_LEVEL`` is optional: trimmed, any letter case, empty or missing means ``INFO``.

Values from the process environment take precedence over values in the ``.env`` file.

The ``.env`` file is read with ``${...}`` variable expansion turned off, so every value is
taken exactly as written. Put a value that holds spaces or ``#`` in single quotes, e.g.
``MYSQL_PASSWORD='your password here'``: an unquoted value is cut at the first `` #``.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from urllib.parse import urlsplit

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

LOG_LEVELS = ("CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG")

_NOT_PLAIN_ORIGIN = (
    "Setting CORS_ORIGINS must list plain origins only: http or https, a host and an "
    "optional port, with no user, path, trailing slash, query or fragment."
)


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

    def with_host(self, host: str) -> Settings:
        """Return a copy that connects to another host (used by failure tests)."""
        return replace(self, mysql_host=host)

    def with_port(self, port: int) -> Settings:
        """Return a copy that connects to another port (used by failure tests)."""
        return replace(self, mysql_port=port)

    def with_password(self, password: str) -> Settings:
        """Return a copy with another password (used by failure tests)."""
        return replace(self, mysql_password=password)

    def with_database(self, database: str) -> Settings:
        """Return a copy that reads ``database`` instead of the main database."""
        return replace(self, mysql_database=database)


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
        raise SettingsError(f"Setting {name} is missing. Add it to analytics-api/.env.")
    if name == "MYSQL_PASSWORD":
        # Used exactly as written; an empty password is allowed if the database accepts it.
        return value
    if not value.strip():
        raise SettingsError(f"Setting {name} is empty. Give it a value in analytics-api/.env.")
    return value.strip()


def parse_port(raw: str) -> int:
    """Turn ``MYSQL_PORT`` into a whole number from 1 to 65535."""
    try:
        port = int(raw)
    except ValueError:
        raise SettingsError("Setting MYSQL_PORT must be a whole number.") from None
    if not 1 <= port <= 65535:
        raise SettingsError("Setting MYSQL_PORT must be between 1 and 65535.")
    return port


def _check_plain_origin(entry: str) -> None:
    """Refuse an entry that is not a plain origin. The message never holds the entry."""
    if "*" in entry:
        raise SettingsError("Setting CORS_ORIGINS must not contain *.")
    parts = urlsplit(entry)
    if parts.scheme not in ("http", "https") or not entry.startswith(parts.scheme + "://"):
        raise SettingsError(_NOT_PLAIN_ORIGIN)
    if not parts.hostname or parts.username is not None or parts.password is not None:
        raise SettingsError(_NOT_PLAIN_ORIGIN)
    if parts.path or parts.query or parts.fragment or "?" in entry or "#" in entry:
        raise SettingsError(_NOT_PLAIN_ORIGIN)
    if parts.netloc.endswith(":"):
        raise SettingsError(_NOT_PLAIN_ORIGIN)
    try:
        port = parts.port
    except ValueError:
        raise SettingsError(_NOT_PLAIN_ORIGIN) from None
    if port is not None and not 1 <= port <= 65535:
        raise SettingsError(_NOT_PLAIN_ORIGIN)


def parse_cors_origins(raw: str) -> tuple[str, ...]:
    """Split the comma list into exact plain origins; refuse an empty list or a bad entry."""
    origins = tuple(part.strip() for part in raw.split(",") if part.strip())
    if not origins:
        raise SettingsError("Setting CORS_ORIGINS must name at least one origin.")
    for origin in origins:
        _check_plain_origin(origin)
    return origins


def parse_log_level(raw: str | None) -> str:
    """Trim and upper-case ``LOG_LEVEL``; empty or missing means ``INFO``."""
    level = (raw or "").strip().upper() or "INFO"
    if level not in LOG_LEVELS:
        raise SettingsError(f"Setting LOG_LEVEL must be one of {', '.join(LOG_LEVELS)}.")
    return level


def load_settings(
    env_file: Path | None = ENV_FILE, environ: Mapping[str, str] | None = None
) -> Settings:
    """Read and check every setting.

    ``env_file`` defaults to ``analytics-api/.env``; ``environ`` defaults to ``os.environ``.
    Both can be replaced in tests.
    """
    values = _read_raw(env_file, environ)
    raw = {name: _required(values, name) for name in REQUIRED_SETTINGS}
    test_database = (values.get("MYSQL_TEST_DATABASE") or "").strip() or None
    return Settings(
        mysql_host=raw["MYSQL_HOST"],
        mysql_port=parse_port(raw["MYSQL_PORT"]),
        mysql_user=raw["MYSQL_USER"],
        mysql_password=raw["MYSQL_PASSWORD"],
        mysql_database=raw["MYSQL_DATABASE"],
        cors_origins=parse_cors_origins(raw["CORS_ORIGINS"]),
        mysql_test_database=test_database,
        log_level=parse_log_level(values.get("LOG_LEVEL")),
    )


def log_level_number(settings: Settings) -> int:
    """The ``logging`` level number for ``settings.log_level``."""
    return logging.getLevelNamesMapping()[settings.log_level]
