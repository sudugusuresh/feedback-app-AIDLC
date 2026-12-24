# Product Feedback Application

A local, single-user application for collecting product feedback and viewing ratings. It has
three parts in one repository:

| Folder | Part | Status |
|--------|------|--------|
| `submission-api/` | Feedback Submission API (FastAPI, port 8000): `POST /api/feedback` | built |
| `analytics-api/` | Feedback Analytics API (FastAPI, port 8001) | not built yet |
| `frontend/` | React UI | not built yet |
| `shared/` | `schema.sql` (the `feedback` table) and `examples/` (validation examples) | built |

Everything runs on your own machine. Nothing is deployed anywhere.

## Prerequisites

- **MySQL 8.0.16 or newer.** The table's rating check (`CHECK (rating BETWEEN 1 AND 5)`)
  needs 8.0.16. You need an account that can create databases and tables.
- **Python 3.12 or newer.** On Windows, `py -3.12 --version` shows whether it is installed.
- **Git Bash** on Windows, to run `scripts/verify.sh` (it comes with Git for Windows). The
  script also needs Python 3.12+ and the virtual environment created below.

## 1. Create the databases

Run this SQL once in your MySQL client. Replace the placeholder names with your own:

```sql
CREATE DATABASE IF NOT EXISTS <dev_database> CHARACTER SET utf8mb4;
CREATE DATABASE IF NOT EXISTS <u2_test_database> CHARACTER SET utf8mb4;
CREATE DATABASE IF NOT EXISTS <u3_test_database> CHARACTER SET utf8mb4;
```

- `<dev_database>` is the development database. The submission API and the analytics API
  must both use this **same** database: the analytics dashboard reads what the submission
  API saves. If their `.env` files name different databases, the dashboard stays empty.
- `<u2_test_database>` and `<u3_test_database>` are the two APIs' **separate** test
  databases. Each name must end in `_test`. Each test run drops and recreates the
  `feedback` table in its own test database, so the two must never be the same.

## 2. Submission API: settings

```bash
cd submission-api
cp .env.example .env
```

Open `submission-api/.env` and fill in your MySQL host, port, user and password, your
`<dev_database>` as `MYSQL_DATABASE` and your `<u2_test_database>` as `MYSQL_TEST_DATABASE`.
`CORS_ORIGINS` is the exact address of the React app, `http://localhost:3000` by default.

- Write the password in **single quotes**, for example
  `MYSQL_PASSWORD='your password here'`. Without quotes the value is cut at the first ` #`
  (a space followed by `#`), because the rest of the line is read as a comment. Inside single
  quotes the value is kept exactly as written; write a single quote inside it as `\'`.
- `.env` is read without `${...}` variable expansion: a value holding `${NAME}` is used
  exactly as written, never replaced by another setting.
- `.env` is ignored by git. Never commit it, and never put connection details in code,
  tests or documents. `.env.example` holds placeholders only.
- The app refuses to start, and names the setting, when a required setting is missing or
  empty, or when `CORS_ORIGINS` is empty or contains `*`.
- `LOG_LEVEL` (optional) sets how much the API writes to its console through its
  `submission_api` logger. Allowed values: `CRITICAL`, `ERROR`, `WARNING`, `INFO`, `DEBUG`
  (any letter case). The default is `INFO` when it is missing or empty; any other value stops
  the app at start with an error naming `LOG_LEVEL`. At `INFO` the console shows the allowed
  CORS origins at start, one line per 4xx answer (method, path and status only) and one
  `ERROR` line per 500 or 503; `DEBUG` adds a line when closing a database connection fails
  (its error type only); at `WARNING` and `ERROR` only the `ERROR` lines remain, and
  `CRITICAL` hides them too. Set it in
  `submission-api/.env`, or as an environment variable of the same name, which takes
  precedence over `.env` (as for every setting).

## 3. Submission API: install

From `submission-api/`, create the virtual environment and install the pinned packages:

```bash
py -3.12 -m venv .venv              # macOS or Linux: python3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # macOS or Linux: .venv/bin/python
```

`requirements.txt` pins every package, direct and indirect. The direct dependencies are
listed in `requirements.in`; to change a version, edit `requirements.in`, reinstall, and
regenerate `requirements.txt` with `pip freeze` in a pull request.

## 4. Submission API: create the table

From `submission-api/`:

```bash
.venv/Scripts/python -m app.create_schema
```

It runs `shared/schema.sql` against `MYSQL_DATABASE` and prints
`create-schema finished: the feedback table is ready in MYSQL_DATABASE.` It only creates the
table when it is missing, so running it again is safe and keeps every row. If MySQL cannot be
reached within 5 seconds, it prints the error type and code and exits with a failure status.

## 5. Submission API: start

From `submission-api/`:

```bash
.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The API listens on `127.0.0.1` only, so other devices on your network cannot reach it. The
console shows one line with the allowed CORS origins, and later one `ERROR` line for each
500 or 503 answer (the error type and MySQL code only, never the submitted values).

### Quick check

In a second terminal, send an empty object. It should answer `422` with four field errors,
and it saves nothing:

```bash
curl -i -X POST http://127.0.0.1:8000/api/feedback -H "Content-Type: application/json" -d "{}"
```

Optionally, send one real feedback. It should answer `201` with
`{"message":"Feedback submitted"}`:

```bash
curl -i -X POST http://127.0.0.1:8000/api/feedback -H "Content-Type: application/json" -d "{\"product\":\"README test\",\"email\":\"readme@example.com\",\"comment\":\"Checking the README steps\",\"rating\":5}"
```

Then remove it from your development database, so it never shows on the dashboard:

```sql
DELETE FROM feedback WHERE product = 'README test';
```

## 6. Submission API: tests and checks

The tests use only the database named by `MYSQL_TEST_DATABASE`. Before touching any database,
the test run stops with an error if that name does not end in `_test` or equals
`MYSQL_DATABASE`. Each run then drops and recreates the `feedback` table in the test database
from `shared/schema.sql`. MySQL must be running.

From the repository root:

```bash
# all tests, with a coverage report (there is no coverage minimum)
submission-api/.venv/Scripts/python -m pytest submission-api/tests --cov=app --cov-report=term

# unit tests only (no database needed)
submission-api/.venv/Scripts/python -m pytest submission-api/tests/test_settings.py submission-api/tests/test_validation.py submission-api/tests/test_shared_examples.py -q
```

Before every pull request, run the whole local pipeline from the repository root in Git Bash:

```bash
bash scripts/verify.sh
```

It stops at the first failure:

1. a secrets check: no `.env` file is tracked by git, and the `MYSQL_PASSWORD` value appears in
   no file git tracks or would add (the password is never printed);
2. `black --check .`;
3. `ruff check .`;
4. `pytest --cov=app --cov-report=term`.

To fix formatting and simple lint findings, run `black .` and `ruff check --fix .` from
`submission-api/` with its virtual environment.

## Shared files

Changes to `shared/` affect more than one part, so the pull request runs every affected
part's tests (there is no CI, so this is done by hand):

| Change | Run the tests of |
|--------|------------------|
| `shared/examples/` | the submission API (`bash scripts/verify.sh`) and the React UI (`npm test` in `frontend/`) |
| `shared/schema.sql` | the submission API (`bash scripts/verify.sh`) and the analytics API (`pytest` in `analytics-api/`) |

A part that does not exist yet is skipped, and the pull request description says so.
`shared/examples/README.md` explains how both test suites check the example files.

## Changing the table

`create_schema` never drops or alters a table: `CREATE TABLE IF NOT EXISTS` leaves an
existing table as it is. So a change to `shared/schema.sql`, or the revert of one, needs a
manual step in your development database: change the table by hand, or drop it and run
`python -m app.create_schema` again, which discards its rows (export them first if you need
them). The test tables are recreated automatically on the next test run.

## Security notes

- The single MySQL admin account in `.env` is for local development only. Before this
  application is ever hosted, give each API a limited MySQL user (the submission API needs
  only `INSERT` on `feedback`) and add a trusted-host check (for example Starlette's
  `TrustedHostMiddleware` for `127.0.0.1` and `localhost`).
- There is no login. Only the browser origins in `CORS_ORIGINS` may call the API, and the API
  accepts only `application/json` bodies.
