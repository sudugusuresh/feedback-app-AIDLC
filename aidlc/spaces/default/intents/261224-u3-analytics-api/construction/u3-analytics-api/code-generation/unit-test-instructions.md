# Unit Test Instructions: u3-analytics-api

## Framework and setup

- **Tools:** pytest with FastAPI's `TestClient` (which needs `httpx`), and pytest-cov. All of them are pinned in `analytics-api/requirements.txt` to Unit 2's versions.
- **Configuration:** the `[tool.pytest.ini_options]` section of `analytics-api/pyproject.toml` sets `testpaths = ["tests"]` and `pythonpath = ["."]`. The coverage settings have no `fail_under`.
- **Database:** tests use only the database named by `MYSQL_TEST_DATABASE` in `analytics-api/.env`. This is this unit's own test database, not Unit 2's.
  - `tests/conftest.py` checks the name before it touches anything. It stops the run if the name does not end in `_test`, or if it equals `MYSQL_DATABASE` ignoring letter case (BR6.4).
  - It then makes sure that database exists, and drops and recreates the `feedback` table in it from `shared/schema.sql`, once per run.
  - Each test starts with an empty table, except in `test_timing.py`.
- **Prerequisites:**
  - the MySQL server named in `.env` is running;
  - `analytics-api/.venv` exists, with `requirements.txt` installed;
  - the commands below run from the workspace root (in Git Bash on Windows).

## Commands (this unit only)

Runner check (it works before any test exists, Step 3):

```bash
analytics-api/.venv/Scripts/python -m pytest analytics-api/tests -q
```

All of this unit's tests, with coverage reported:

```bash
analytics-api/.venv/Scripts/python -m pytest analytics-api/tests --cov=app --cov-report=term
```

Unit tests only (no database needed):

```bash
analytics-api/.venv/Scripts/python -m pytest analytics-api/tests/test_settings.py analytics-api/tests/test_analytics.py -q
```

Format and lint checks (Step 11):

```bash
analytics-api/.venv/Scripts/python -m black --check analytics-api
analytics-api/.venv/Scripts/python -m ruff check analytics-api
```

## Expected coverage targets

There is no floor (team Testing Posture). Coverage is measured and reported, and it never fails a run. No coverage threshold is set in any configuration.

## Tests per component (Standard strategy)

| Test file | Component | Kind | About |
|-----------|-----------|------|-------|
| `test_guard.py` | test database guard and setup | integration | 6 |
| `test_settings.py` | settings | unit (one subprocess test) | 12 test functions, the CORS cases parametrized |
| `test_storage.py` | storage and the stub servers | integration | 14 |
| `test_analytics.py` | analytics rules | unit | 12 |
| `test_api.py` | main, errors and models | integration | 26 |
| `test_readonly.py` | read-only proof | integration and unit | 5 |
| `test_timing.py` | timing with 10,000 rows | integration | 5 |

## Mocking and stubbing

- **No mocking of MySQL.** Integration tests use the real `_test` database.
- **Real failures:**
  - a closed local port, by binding and releasing a free port;
  - a wrong password, set through `use_settings(test_settings.with_password(...))`;
  - a missing table, dropped and then recreated in `finally`;
  - a lock wait, by a second PyMySQL connection holding `LOCK TABLES feedback WRITE`, released in `finally`.
- **Stub servers** (`tests/stubs.py`, standard-library `socket`, on `127.0.0.1`) for a silent server, a stalled query and a dropped connection. Each records the step it reached, and each test asserts that step.
- **Settings:** `Settings` is replaced through `app.dependency_overrides[get_settings]`, via the `use_settings` fixture, which re-checks the `_test` guard. `.env` is never edited.
- **Forced 500:** a test-only route override raises an exception inside the app.
- **Read-only proof:** `pymysql.connections.Connection.query` is wrapped, and statements are recorded only while a request is handled.
- **Connection close counting:** `Connection.close` is wrapped.
- **Logs:** checked with pytest's `caplog`.

## Test data

- **Rows:** each test inserts the rows it needs directly into the test table, after the autouse fixture has emptied it.
- **Timing data:** `test_timing.py` fills 10,000 rows once with `executemany`, over 50 products, all ratings and a year of `created_at` values with ties. It empties the table when it finishes.
- **Read-back values:** AC1.1.5 uses quoted and SQL-looking text, AC1.3.5 uses a comment of 1000 emoji, and there is a `<script>` text.
- **No real data:** no test reads or writes the development database, and no real connection details appear in any test file.
