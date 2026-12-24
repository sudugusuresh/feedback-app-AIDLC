# Unit Test Instructions: u2-submission-api

## Framework and setup

- **Tools:** pytest with FastAPI's `TestClient` (which needs `httpx`), and pytest-cov. All are pinned in `submission-api/requirements.txt`.
- **Configuration:** the `[tool.pytest.ini_options]` section of `submission-api/pyproject.toml`, with `testpaths = ["tests"]` and `pythonpath = ["."]`.
- **Database:** tests use only the database named by `MYSQL_TEST_DATABASE` in `submission-api/.env`.
  - `tests/conftest.py` stops the run before touching anything if that name does not end in `_test`, or if it equals `MYSQL_DATABASE` (BR6.4).
  - It then drops and recreates the `feedback` table in that database from `shared/schema.sql`, once per run.
- **Prerequisites:**
  - the MySQL server named in `.env` is running;
  - `submission-api/.venv` exists, with `requirements.txt` installed;
  - the commands below run from the workspace root, in Git Bash on Windows.

## Commands (this unit only)

Runner check (works before any test exists, Step 4):

```bash
submission-api/.venv/Scripts/python -m pytest submission-api/tests -q
```

All of this unit's tests, with coverage reported:

```bash
submission-api/.venv/Scripts/python -m pytest submission-api/tests --cov=app --cov-report=term
```

Unit tests only (no database needed):

```bash
submission-api/.venv/Scripts/python -m pytest submission-api/tests/test_settings.py submission-api/tests/test_validation.py submission-api/tests/test_shared_examples.py -q
```

The full local pipeline (secrets check, Black, Ruff, tests with coverage):

```bash
bash scripts/verify.sh
```

## Expected coverage targets

There is no floor (team Testing Posture): coverage is measured and reported, and never fails a run. No coverage threshold is set in any configuration.

## Tests per component (Standard strategy)

| Test file | Component | Kind | About |
|-----------|-----------|------|-------|
| `test_settings.py` | settings | unit | 6 |
| `test_validation.py` | validation | unit | 10 |
| `test_shared_examples.py` | validation and the shared examples | unit, parametrized per example | 4 test functions |
| `test_schema.py` | schema and create_schema | integration | 5 |
| `test_storage.py` | storage and clock | integration | 9 |
| `test_api.py` | main and errors | integration | 18 |

## Mocking and stubbing

- **No mocking of MySQL.** Integration tests use the real `_test` database.
- Failures are produced for real:
  - a closed local port, found by binding and releasing a free port;
  - a wrong password, by changing the password in an overridden `Settings`;
  - a missing table, by dropping it in a fixture and then recreating it;
  - a lock, by a second PyMySQL connection holding `LOCK TABLES feedback WRITE` in a background thread for 4 seconds.
- `Settings` and the clock are replaced through `app.dependency_overrides` (`get_settings`, `get_clock`).
- A forced 500 comes from a test-only override that raises inside the route.
- Logs are checked with pytest's `caplog`.

## Test data

- Each test that writes rows clears the `feedback` table in the test database first, through a fixture.
- The 10,000-row timing test seeds rows with one batched `executemany`.
- Example inputs come only from `shared/examples/*.json`, loaded by name.
- No test reads or writes the development database. No real connection details appear in any test file.
