# Code Generation Plan: u2-submission-api

## Summary

- Builds: the Feedback Submission API (FastAPI, POST /api/feedback), the shared table definition and examples, the create-schema command, `scripts/verify.sh` and the root README's U2 sections
- Touches: `.gitignore` (root), `submission-api/` (new), `shared/schema.sql` and `shared/examples/*.json` (new), `scripts/verify.sh` (new), `README.md` (new)
- Tests: about 50 pytest tests (unit tests for settings, validation and the shared examples; integration tests against the MySQL `_test` database for schema, storage and the API, including the timing, concurrency and stalled-insert tests)

## Inputs

- `functional-design/` (`entities.md`, `rules.md` BR1.1 to BR6.4, `functional-spec.md` W1 to W5);
- `nfr-requirements/` and `nfr-design/`, including the gate fixes R-01 to R-07;
- `infrastructure-design/`, including the fixes R-01 to R-09;
- `inception/contract-design/contract-summary.md` (C1, C3, C4, C5);
- `inception/units-generation/unit-of-work.md` (U2);
- `inception/requirements-analysis/requirements.md`.

**Testing Contract:** test-after (team). Each layer is implemented first, and then its tests are written and run. Strategy Standard, with no coverage floor: coverage is reported only.

**Package name:** `app`, which replaces `feedback_submission` (infrastructure-specification.md, R-04).

## Steps

Steps 1 and 2 are done in the main conversation before the developer starts, because Step 2 asks the person for their MySQL details. The developer starts at Step 3.

- [x] **Step 1: Root `.gitignore` first (cicd-pipeline R-01; NFR1.2).** Add a U2 block outside the AI-DLC markers, with `.env`, `**/.env`, `.venv/`, `**/.venv/`, `__pycache__/`, `.pytest_cache/`, `.coverage` and `htmlcov/`. Keep every existing line unchanged. This is the person's file, changed because they asked for it at the Infrastructure Design gate. *Stories: US1.1 (secrets rule), US4.1.*
- [x] **Step 2: MySQL details into `submission-api/.env` (project rules).**
  - Ask the person for host, port, user, password, the development database name and the U2 test database name (which must end in `_test`).
  - Write them to `submission-api/.env` with `CORS_ORIGINS=http://localhost:3000` and `LOG_LEVEL=INFO`.
  - Confirm that `git check-ignore submission-api/.env` succeeds.
  - Never print the password.
- [x] **Step 3: Project skeleton and configuration.**
  - `submission-api/requirements.in` lists the ten direct dependencies (tech-stack-decisions.md).
  - Create `submission-api/.venv` with Python 3.12+. Install from `requirements.in`, then write `requirements.txt` with `pip freeze`, so every package, direct and indirect, is pinned with `==` (NFR4.5).
  - `submission-api/pyproject.toml` holds the configuration for Black, Ruff and pytest (`testpaths = ["tests"]`, `pythonpath = ["."]`) and nothing else.
  - `submission-api/.env.example` uses placeholder values only. Its comments say that `MYSQL_DATABASE` must equal U3's development database and that `MYSQL_TEST_DATABASE` must be U2's own database ending in `_test` (R-06).
  - `submission-api/app/__init__.py`.
  - *Stories: US1.1, US4.1.*
- [x] **Step 4: Test runner bootstrap.**
  - `submission-api/tests/__init__.py`.
  - `submission-api/tests/conftest.py`:
    - load the settings;
    - stop the whole run with a clear error if the test database name does not end in `_test` or equals the main name, before touching anything (BR6.4, NFR4.4);
    - make sure the test database exists;
    - provide fixtures for a test-database `Settings`, a fixed clock and a `TestClient` with dependency overrides.
  - Run the unit-scoped command from `unit-test-instructions.md` with no tests yet, to prove the runner works.
- [x] **Step 5: Data model and database: implement.**
  - **Databases:** create the development and test databases if they are missing (`CREATE DATABASE IF NOT EXISTS ... CHARACTER SET utf8mb4`), using the `.env` values through PyMySQL. This is the README's SQL script, run once.
  - **`shared/schema.sql`:** `CREATE TABLE IF NOT EXISTS feedback`, with exactly the C3 columns (ADR-008):
    - `id` BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY;
    - `product` VARCHAR(100) NOT NULL;
    - `product_key` VARCHAR(300) NOT NULL COLLATE utf8mb4_bin, with index `idx_feedback_product_key` (C3 `index: true`);
    - `email` VARCHAR(254) NOT NULL;
    - `comment` VARCHAR(1000) NOT NULL;
    - `rating` TINYINT NOT NULL with `CHECK (rating BETWEEN 1 AND 5)`;
    - `created_at` DATETIME(6) NOT NULL;
    - table charset `utf8mb4`.
  - **`submission-api/app/create_schema.py`** (`python -m app.create_schema`, W2): reaches the main database within 5 s, runs `shared/schema.sql`, prints success or a clear error with a non-zero exit, and never prints secrets (BR6.1).
  - **`shared/examples/email-in-text.json`, `length.json`, `trimming.json`, `email-format.json`:**
    - in the C4 format;
    - with examples exactly as `shared/examples/README.md` says, including the agreed cases: `josé@exemplo.com` accepted inside text, `mail ravi@example.com.` and `ravi@example.com,thanks` rejected, `ravi@example.com1` rejected, and the U+017F and U+212A examples (entities.md SharedExample).
  - *Stories: US1.1 (AC1.1.3), US1.3; data elements named by contract C3.*
- [x] **Step 6: Data model and database: tests** (`tests/test_schema.py`, integration against `_test`):
  - the table has the C3 columns and types;
  - `product_key` uses `utf8mb4_bin` and has an index;
  - the rating CHECK refuses 0 and 6;
  - `create_schema` run twice keeps existing rows (NFR9.6);
  - every example file parses and follows the C4 format.
  - Run them.
- [x] **Step 7: Data access: implement.**
  - **`app/clock.py`:** `Clock`, `utc_now()`.
  - **`app/settings.py`:**
    - reads `submission-api/.env`, found relative to the file, and the environment;
    - required: `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`, `CORS_ORIGINS`; optional: `MYSQL_TEST_DATABASE`, and `LOG_LEVEL` (default INFO);
    - a missing or empty setting raises an error naming it, never its value (BR6.2, NFR1.3);
    - `CORS_ORIGINS` that is empty or contains `*` is refused (NFR2.1, R-07).
  - **`app/storage.py`:** `save(submission, settings, clock)`:
    - opens PyMySQL with `connect_timeout=5`, `read_timeout=3`, `write_timeout=3`, `autocommit=True`, `charset="utf8mb4"` and `init_command="SET SESSION lock_wait_timeout = 2, innodb_lock_wait_timeout = 2"`;
    - reads the clock after connecting, then runs one `INSERT` with `%s` bound values, and closes the connection in `finally`;
    - maps errors as in reliability-design.md: any connect-phase exception, codes 2006 and 2013, and code 1205 become `StorageUnavailable`; every other error becomes `StorageError`;
    - each exception carries the original class name and the MySQL code.
  - *Stories: US1.1 (AC1.1.1, AC1.1.4), US1.4, US2.4 (AC2.4.3).*
- [x] **Step 8: Data access: tests.**
  - `tests/test_settings.py`:
    - a missing setting is named;
    - an empty setting is refused;
    - `CORS_ORIGINS` with `*` is refused, and so is an empty one;
    - the comma list is parsed;
    - `LOG_LEVEL` defaults to INFO.
  - `tests/test_storage.py`, integration:
    - an insert stores exact values;
    - `created_at` equals the fixed UTC clock (NFR8.1);
    - text such as `x'); DROP TABLE feedback;--` is stored unchanged (NFR3.1);
    - a closed local port gives `StorageUnavailable` within 8 s;
    - a wrong password gives `StorageUnavailable` with code 1045;
    - a missing table gives `StorageError` with code 1146;
    - a table locked by a second connection for 4 s gives `StorageUnavailable`; once the lock is released, no row was saved (NFR9.5, Q1);
    - the session lock limits are 2.
  - Run them.
- [x] **Step 9: Business logic: implement** (`app/validation.py`):
  - pure functions for BR1.2 to BR3.8:
    - one JSON object;
    - other fields ignored;
    - trim with the White_Space set plus U+FEFF;
    - required, text and blank checks;
    - rating a JSON integer from 1 to 5, with bool refused;
    - length in code points;
    - email-in-text detection on product and comment;
    - the email shape with letters A to Z only;
  - the C1 field messages, the fixed rule order and one error per field;
  - `FeedbackSubmission`;
  - `build_product_key` (BR4.1: trim, collapse whitespace, lower-case, no normalization).
  - *Stories: US1.2, US1.3, US1.1 (AC1.1.2).*
- [x] **Step 10: Business logic: tests.**
  - `tests/test_validation.py`:
    - a valid body;
    - each field missing, blank or of the wrong type;
    - rating `true`, `3.0` and `"3"` refused;
    - several invalid fields each reported once, in order;
    - `product_key` collapse and lower-casing, with no normalization;
    - a non-object body.
  - `tests/test_shared_examples.py`: loads the four files by name and checks each example exactly as the `shared/examples/README.md` table says.
  - Run them.
- [x] **Step 11: API: implement.**
  - **`app/errors.py`:**
    - the `FieldError` and `ErrorResponse` models;
    - the fixed messages;
    - handlers for 404, 405 (no redirect, BR1.5), request-validation errors, 422, `StorageUnavailable` (503) and `StorageError` (500), all in the C5 shape;
    - each 500 or 503 handler logs method, path, status, class name and code (NFR9.4).
  - **`app/main.py`:**
    - sets up the `submission_api` logger from `LOG_LEVEL` and logs the CORS origins (NFR9.7, NFR9.8);
    - adds the error-catching middleware first, then `CORSMiddleware` as the outermost layer (POST and OPTIONS, Content-Type, no credentials);
    - provides the `raw_body` async dependency and the `get_settings` and `get_clock` dependencies;
    - has the plain `def` route `POST /api/feedback`: `application/json` only (BR1.1), `json.loads` with the last duplicate key winning (BR1.4), validate, `storage.save`, then 201 `{"message": "Feedback submitted"}`;
    - turns off `redirect_slashes`.
  - *Stories: US1.1 to US1.4, US2.4 (AC2.4.3, 404 and 405), US4.1 (AC4.1.3 CORS).*
- [x] **Step 12: API: tests** (`tests/test_api.py`, integration):
  - 201 and a read-back of the stored row;
  - 422 for an empty `{}` body with all field errors;
  - `text/plain` gives 422 and saves nothing (NFR2.3);
  - a non-JSON body gives 422;
  - unknown fields are ignored;
  - a GET gives 405, `/api/feedback/` gives 404 with no redirect, and an unknown path gives 404;
  - every error body is exactly `{message, errors}`;
  - CORS:
    - an allowed origin gets the headers on 201, 422 and a forced 500 (NFR2.2);
    - an unknown origin gets no header;
    - a preflight succeeds;
  - a closed local port gives 503, and the same app instance gives 201 once pointed back at the database (NFR9.3);
  - a wrong password gives 503;
  - 4xx answers come in under 100 ms with the database port closed (NFR6.2);
  - while one POST is stalled on a table lock, a second request (a 422) is answered within 1 s (R-01);
  - 5 parallel POSTs give 5 rows (NFR6.5);
  - one POST with 10,000 seeded rows takes under 1 s (NFR6.1);
  - logs from a 500 or 503 hold no submitted values and no MySQL message text (NFR1.4, NFR1.5).
  - Run the whole unit suite.
- [x] **Step 13: Environment and build configuration** (`scripts/verify.sh`, Git Bash):
  - the secrets check:
    - fail if any `.env` file is tracked;
    - fail if the `.env` password is in a tracked file, using a fixed-string search fed on standard input;
    - never print the password;
  - then `black --check .`, `ruff check .`, and `pytest --cov=app --cov-report=term`, run in `submission-api/` with its virtual environment, stopping at the first failure.
  - Run `black .` and `ruff check --fix .` once, then run `scripts/verify.sh` green.
- [x] **Step 14: Documentation and traceability.** Write the root `README.md` with U2's sections:
  - prerequisites, including MySQL 8.0.16+ for the rating CHECK (ADR-008) and what `verify.sh` needs on Windows (Git Bash);
  - the SQL to create the databases, with placeholder names (`<dev_database>`, `<u2_test_database>`, `<u3_test_database>`) (R-05);
  - that U2 and U3 must use the same development database but separate test databases (R-06);
  - filling in `.env` from `.env.example`;
  - install from `requirements.txt`;
  - `python -m app.create_schema`;
  - start with `uvicorn app.main:app --host 127.0.0.1 --port 8000`;
  - the quick check: a `{}` POST that expects 422 and saves nothing, then an optional real submission with product `README test` and `DELETE FROM feedback WHERE product = 'README test';` (R-09);
  - running the tests and `scripts/verify.sh`;
  - the shared-file test rule: examples go to U2 and U1, the schema to U2 and U3;
  - that reverting a table change needs a manual database step (R-08);
  - that the admin account is for local development only, and a limited MySQL user plus a trusted-host check are needed before any hosting (NFR Design R-08);
  - no real connection details anywhere.

  Then follow the README steps once by hand. The code summary, source manifest and traceability are written after the build.

## Story-to-step traceability

| Story | Steps |
|-------|-------|
| US1.1 Save a valid feedback | 1, 2, 3, 5, 6, 7, 8, 9, 11, 12, 14 |
| US1.2 Reject missing, blank or wrongly typed fields | 9, 10, 11, 12 |
| US1.3 Reject invalid values | 5, 9, 10, 11, 12 |
| US1.4 Clear error when feedback cannot be saved | 7, 8, 11, 12 |
| US2.4 (U2 part: 404, 405, 5xx shape) | 7, 11, 12 |
| US4.1 (U2 part: README and CORS) | 1, 3, 11, 12, 13, 14 |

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
