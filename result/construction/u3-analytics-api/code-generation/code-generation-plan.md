# Code Generation Plan: u3-analytics-api

## Summary

- Builds: the Feedback Analytics API (FastAPI on 127.0.0.1:8001; GET products, overall and feedback), read-only, plus the root README's U3 section
- Touches: `analytics-api/` (new), and a new U3 section in `README.md`; `shared/` and `submission-api/` are not changed
- Tests: about 80 pytest tests (unit tests for settings and the analytics rules; integration tests against this unit's own `_test` database for storage and the API, including the read-only proof, stub-server and lock-wait failures, and the 10,000-row timing tests)

## Inputs

- `functional-design/` (`entities.md`, `rules.md` BR1.1 to BR6.4, `functional-spec.md` WF1 to WF7, including the gate fixes);
- `nfr-requirements/` (including the gate fixes R-08 to R-14);
- `nfr-design/` (including the gate fixes R-01 to R-10);
- `infrastructure-design/`;
- `inception/contract-design/contract-summary.md` (C2, C3, C5);
- `inception/units-generation/unit-of-work.md` (U3);
- `inception/requirements-analysis/requirements.md`;
- `lead-proposals.md`, which keeps the package name `app`.

**Testing Contract:** test-after (team). Each layer is implemented first, then its tests are written and run. The strategy is Standard, with no coverage floor; coverage is reported only.

**The person's standing instructions:**
- follow Unit 2's decisions and module layout;
- the package is named `app`;
- import no code from `submission-api/`;
- do not edit `shared/`;
- write no real database names in any document.

## Steps

Step 1 is done in the main conversation before the developer starts, because it asks the person for their MySQL details. The developer starts at Step 2.

- [x] **Step 1: MySQL details into `analytics-api/.env` (project rules).**
  - Ask the person for the host (`127.0.0.1` recommended, performance-requirements.md Known limit), the port, the user and the password. Also ask for the main database name (the same development database that Unit 2 writes to) and this unit's own test database name. The test name must end in `_test` and differ from Unit 2's.
  - Write them to `analytics-api/.env` with `CORS_ORIGINS=http://localhost:3000` and `LOG_LEVEL=INFO`.
  - Confirm that `git check-ignore analytics-api/.env` succeeds; the root `.gitignore` already has `**/.env`.
  - Never print the password.
  - *Stories: US4.1.*
- [x] **Step 2: Project skeleton and configuration.**
  - `analytics-api/requirements.in`: the ten direct dependencies (tech-stack-decisions.md).
  - `analytics-api/requirements.txt`: exactly the lines of `submission-api/requirements.txt`, so every package is pinned `==` to Unit 2's versions (Q3 = A, NFR4.5).
  - Create `analytics-api/.venv` with Python 3.12+ and run `pip install -r requirements.txt`. Then check that `pip freeze` matches `requirements.txt`.
  - `analytics-api/pyproject.toml`: the same Black and Ruff settings as Unit 2. pytest has `testpaths = ["tests"]` and `pythonpath = ["."]`. Coverage has no `fail_under` (NFR4.2).
  - `analytics-api/.env.example`:
    - placeholders, except `MYSQL_HOST=127.0.0.1`;
    - comments say that `MYSQL_DATABASE` is the development database Unit 2 writes to, and that `MYSQL_TEST_DATABASE` is this unit's own database ending in `_test`;
    - `CORS_ORIGINS` and `LOG_LEVEL` are documented.
  - `analytics-api/app/__init__.py`.
  - *Stories: US4.1.*
- [x] **Step 3: Test runner bootstrap.**
  - `analytics-api/tests/__init__.py`.
  - `analytics-api/tests/conftest.py`:
    - loads the settings;
    - stops the whole run before touching any database if `MYSQL_TEST_DATABASE` does not end in `_test`, or equals `MYSQL_DATABASE` ignoring case (BR6.4, NFR4.4);
    - makes sure the test database exists (`CREATE DATABASE IF NOT EXISTS`);
    - drops and recreates `feedback` there from `shared/schema.sql`, once per run;
    - provides the `test_settings` and `use_settings(settings)` fixtures, with the guard re-checked on every override (reliability-design.md, Test seams);
    - provides an autouse fixture that empties the table before each test, which `test_timing.py` turns off;
    - provides an app `TestClient`.
  - Run the runner check from `unit-test-instructions.md` to prove the runner works.
- [x] **Step 4: Data model and database: tests of the test-table setup and the guard.** This unit adds no table, column or index, and the app never changes the schema (BR5.1). So this layer is only the test database setup.
  - `tests/test_guard.py`:
    - a name without `_test` is refused;
    - a name equal to the main one is refused;
    - a name differing only in letter case is refused;
    - a valid name passes;
    - `use_settings` refuses a copy whose database fails the guard.
  - Also check that the recreated table has the C3 columns from `shared/schema.sql`.
  - Run them.
  - *Stories: US2.4.*
- [x] **Step 5: Data access: implement.**
  - **`app/settings.py`:**
    - reads `analytics-api/.env`, found relative to the file, with `dotenv_values(interpolate=False)`, and the environment, which wins;
    - required settings: `MYSQL_HOST`, `MYSQL_PORT` (1 to 65535), `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE` and `CORS_ORIGINS`;
    - optional settings: `MYSQL_TEST_DATABASE`, and `LOG_LEVEL` (trimmed, any letter case, empty means `INFO`, one of five values);
    - `CORS_ORIGINS` is parsed with `urlsplit`, entry by entry: `http` or `https`, a host, an optional port from 1 to 65535, no user, path, query, fragment or `*`; an empty list is refused;
    - a bad setting raises `SettingsError("Setting <NAME> ...")` with no value, and conversions are re-raised `from None`;
    - `Settings` is a frozen dataclass with `with_host`, `with_port`, `with_password` and `with_database`.
  - **`app/storage.py`:**
    - `open_connection` uses `connect_timeout=5`, `read_timeout=3`, `write_timeout=3`, `autocommit=True`, `charset="utf8mb4"` and `init_command="SET SESSION lock_wait_timeout = 2, innodb_lock_wait_timeout = 2"`;
    - `read_product_rows`, `read_totals` (returning `int`) and `read_feedback_list(filter)` each run one fixed `SELECT` (performance-design.md) and close the connection in `finally`;
    - the error mapping is: a connect-phase failure, 1205, 2006 or 2013 becomes `StorageUnavailable`; any other `MySQLError` becomes `StorageError`; each carries only the class name and code.
  - *Stories: US2.1 to US2.4 (AC2.4.1, AC2.4.2).*
- [x] **Step 6: Data access: tests.**
  - **`tests/stubs.py`:** `SilentServer`, `StallingServer` and `DroppingServer` (a minimal MySQL handshake offering `mysql_native_password`). Each records the step it `reached` (reliability-design.md).
  - **`tests/test_settings.py`:**
    - a missing setting is named;
    - a bad port is refused without echoing its value;
    - every `CORS_ORIGINS` case in the security-design.md table;
    - the `LOG_LEVEL` cases: none, `debug`, `LOUD`;
    - `${X}` is kept literally;
    - a refused start in a subprocess: the last line names the setting, the exit code is non-zero, and a known secret-like value appears nowhere in the output (NFR9.13).
  - **`tests/test_storage.py`, integration:**
    - each read returns the right columns and never `email`;
    - `read_totals` returns `int` values;
    - the session lock limits are 2;
    - a closed port gives `StorageUnavailable`, with no connection recorded;
    - a wrong password gives `StorageUnavailable`;
    - a missing table gives `StorageError` 1146, and the table is recreated in `finally`;
    - a silent server and a stalled query each give `StorageUnavailable` in under 9 s, with `reached` asserted;
    - a dropped connection gives 2013;
    - the connection is closed exactly once after a success, a query error and a lost connection (NFR6.8).
  - Run them.
- [x] **Step 7: Business logic: implement** (`app/analytics.py`, pure functions):
  - `parse_filter`: missing means `recent`; the first value is used; only the exact `recent`, `high` and `low` are accepted; anything else gives 400 "Unknown filter. Use one of: recent, high, low." (BR2.2);
  - `product_ratings(rows)`: group by byte-exact `product_key`, count, sum, take the display name from the latest `(created_at, id)`, and order by count descending, then the case-folded name, then the `product_key` bytes (BR1.1 to BR1.4);
  - `overall_rating(total, count)`: `null` when the count is 0 (BR2.1, BR2.5);
  - `round_half_up_tenths(total, count)` (BR3.1, whole-number formula);
  - `format_created_at`: ISO 8601 UTC with `Z`, trailing fractional zeros dropped (BR3.2);
  - text is returned unchanged (BR4.2).
  - *Stories: US2.1, US2.2, US2.3.*
- [x] **Step 8: Business logic: tests** (`tests/test_analytics.py`, unit):
  - rounding: 9/4 gives `2.3`, 47/20 gives `2.4`, 15/4 gives `3.8`, 13/4 gives `3.3`, 16/4 gives `4.0` and 7/3 gives `2.3`, plus a comparison with `Decimal` ROUND_HALF_UP for counts from 1 to 200;
  - the AC2.1.1 example: four spellings make one entry with display name `phone  x`;
  - the order with ties;
  - filter parsing: missing, repeated, `HIGH`, empty, and an injection-like value;
  - `created_at` with and without a fraction.
  - Run them.
- [x] **Step 9: API: implement.**
  - **`app/models.py`:** `ProductRating`, `ProductRatingList`, `OverallRating`, `FeedbackListItem` and `FeedbackList`, with exactly the C2 fields.
  - **`app/errors.py`:**
    - the `ErrorResponse` model;
    - the endpoint messages "Could not load the product ratings.", "Could not load the overall rating." and "Could not load the feedback list.";
    - handlers for 400, 404, 405, `StorageUnavailable` (503) and `StorageError` (500), all with the body `{message, errors: []}`;
    - log lines as in observability-design.md.
  - **`app/main.py`:**
    - loads the settings at import;
    - sets up the `analytics_api` logger from `LOG_LEVEL` and logs the CORS origins;
    - turns off `docs_url`, `redoc_url`, `openapi_url` and `redirect_slashes`;
    - adds the error-catching middleware, then `CORSMiddleware` (GET and OPTIONS, no credentials) as the outermost layer;
    - provides the `get_settings` dependency;
    - has three plain `def` routes, `GET /api/analytics/products`, `/overall` and `/feedback`.
  - *Stories: US2.1 to US2.4, US4.1 (CORS).*
- [x] **Step 10: API: tests.**
  - **`tests/test_api.py`, integration:**
    - the three success shapes have exactly the C2 keys and no `email`;
    - the order of each filter;
    - at most 10 items;
    - empty-table answers (BR2.5);
    - read-back of AC1.1.5 (quoted and SQL-looking text, in the list and as the display name) and AC1.3.5 (a comment of 1000 emoji);
    - `<script>` text comes back unchanged;
    - 400 for a bad filter, with no connection opened;
    - 404 for an unknown path, a trailing slash, `/docs`, `/redoc` and `/openapi.json`;
    - 405 for POST, PUT, PATCH and DELETE on each path, with the table unchanged;
    - CORS headers for an allowed origin on 200, 400, 404, 405, a forced 500 and a 503; no header for an unknown origin; a preflight;
    - a closed port gives 503 on each endpoint with its own message;
    - recovery to 200 with no restart;
    - silent server, stalled query and lock-wait 1205 each run once on `/overall` (Q1 = A). The lock test checks code 1205 in the log and a time of at least 1.5 s and under 3 s;
    - logs from a 500 or 503 hold no values and no message text.
  - **`tests/test_readonly.py`:**
    - the capture at `Connection.query`, recording only while a request is handled;
    - the per-endpoint exact-statement, `SELECT *` and whole-word checks from security-design.md, over every endpoint and filter;
    - a unit test of the checker itself, with known good and bad statements.
  - **`tests/test_timing.py`:** its own module that fills 10,000 rows once and times five calls separately, each under 1 s.
  - Run the whole unit suite.
  - *Stories: US1.1 (AC1.1.5), US1.3 (AC1.3.5), US2.1 to US2.4, US4.1.*
- [x] **Step 11: Environment and build checks.**
  - In `analytics-api/`, run `black .` and `ruff check --fix .` once.
  - Then run `black --check .`, `ruff check .` and the coverage command from `unit-test-instructions.md`, all green.
  - Confirm that `git diff --stat -- ':/shared' ':/submission-api'` and `git status --porcelain -- ':/shared' ':/submission-api'` are empty (NFR1.7).
  - Confirm that `git check-ignore analytics-api/.env` succeeds.
- [x] **Step 12: Documentation.**
  - Add a U3 section to the root `README.md` (NFR5.1). This is the person's file; only the new section is added, and the rest is unchanged. The section covers:
    - prerequisites (Unit 2's create-schema command has built `feedback` in the development database);
    - creating this unit's own test database with a placeholder name (`<u3_test_database>`), and that each unit needs its own;
    - filling in `analytics-api/.env` from `.env.example`, and why the host is `127.0.0.1`;
    - `pip install -r requirements.txt` in a virtual environment;
    - `uvicorn app.main:app --host 127.0.0.1 --port 8001`;
    - a quick check with `GET /api/analytics/overall`;
    - running the tests and the checks of Step 11;
    - that the admin account is for local development only.
  - No real connection details appear anywhere.
  - Then follow the README steps once by hand: start uvicorn and call the three endpoints.
  - The code summary, source manifest and traceability are written after the build.

## Story-to-step traceability

| Story | Steps |
|-------|-------|
| US1.1 (U3 part: AC1.1.5 read-back) | 10 |
| US1.3 (U3 part: AC1.3.5 read-back) | 10 |
| US2.1 Product-wise ratings | 5, 6, 7, 8, 9, 10 |
| US2.2 Overall rating | 5, 6, 7, 8, 9, 10 |
| US2.3 Filtered list of 10, no email | 5, 6, 7, 8, 9, 10 |
| US2.4 Read-only and error answers | 3, 4, 5, 6, 9, 10, 11 |
| US4.1 (U3 part: README, CORS, settings) | 1, 2, 5, 6, 9, 10, 11, 12 |

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "team",
  "ordering": "Implement each applicable testable layer of a unit first, then write and run that layer's tests before the unit is considered done.",
  "scope": "classic",
  "test_strategy": "standard",
  "project_type": "greenfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "We write automated tests for every unit, after implementing each testable layer.\n\n- **Methodology**: test-after\n- **Ordering**: Implement each applicable testable layer of a unit first, then write and run that layer's tests before the unit is considered done.\n- **Methodology evidence**: The person chose test-after in the interview (Q4, answer A), which is also the `org.md` default for the `classic` scope; the request asks for automated tests for each unit without naming a test-first method.\n- Test strategy is `Standard`; it sets test volume and types.\n- No coverage floor: coverage is measured and reported (pytest-cov for the\n  APIs, Vitest coverage for the UI) but never fails a build (Q5).\n- APIs (Units 2 and 3): `pytest` with FastAPI's `TestClient`, covering valid\n  submissions, missing, blank and invalid fields, and empty-data analytics\n  responses.\n- API tests run against a separate MySQL test database, configured through its\n  own `.env` values and never the development database (Q6).\n- UI (Unit 1): Vitest with React Testing Library; component tests mock the\n  backend API calls (Q7).\n- Every unit's existing tests stay green before its pull request merges."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Keep the existing test suite green.",
      "This scope adds no extra new-test floor beyond the selected test strategy."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "test-after",
    "runner_step": "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
      "Data model / database behavior - implement.",
      "Data model / database behavior - write and run its tests after implementation.",
      "Repository / data access - implement.",
      "Repository / data access - write and run its tests after implementation.",
      "Business logic - implement.",
      "Business logic - write and run its tests after implementation.",
      "API / endpoint - implement.",
      "API / endpoint - write and run its tests after implementation.",
      "Frontend behavior - implement.",
      "Frontend behavior - write and run its tests after implementation.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:0edf17b55e9b42379efbe3a0c4d84ad5f7ab5c1e478a61809dddd0a0c8ec30f6",
  "contract_sha256": "sha256:3a1c33c11468db7c10a24f05383463b00944fdf99204cc000e7124feb4a084b9"
}
```
