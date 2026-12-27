# Product Feedback Application

A local, single-user application for collecting product feedback and viewing ratings. It has
three parts in one repository:

| Folder | Part | Status |
|--------|------|--------|
| `submission-api/` | Feedback Submission API (FastAPI, port 8000): `POST /api/feedback` | built |
| `analytics-api/` | Feedback Analytics API (FastAPI, port 8001) | not built yet |
| `frontend/` | React UI (port 3000): the feedback form and the analytics page | built |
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

## U3: Feedback Analytics API (`analytics-api/`, port 8001)

A read-only FastAPI app with three endpoints: `GET /api/analytics/products`,
`GET /api/analytics/overall` and `GET /api/analytics/feedback?filter=recent|high|low`. It only
reads the `feedback` table that the submission API writes. It never sends anything but
`SELECT` statements (plus one statement that sets the session's lock-wait limits), and it never
reads or returns the email column.

### Prerequisites

- MySQL is running, and the submission API's create-schema command
  (`.venv/Scripts/python -m app.create_schema` in `submission-api/`, step 4 above) has built
  the `feedback` table in your `<dev_database>`. The analytics API never creates or changes
  that table.
- Python 3.12 or newer.

### Its own test database

The analytics API needs its **own** test database, separate from the submission API's. Each
unit's test run drops and recreates the `feedback` table in its test database, so two units
must never share one. If you did not create it in step 1 above, run this once in your MySQL
client, with your own name in place of the placeholder (it must end in `_test`):

```sql
CREATE DATABASE IF NOT EXISTS <u3_test_database> CHARACTER SET utf8mb4;
```

### Settings

```bash
cd analytics-api
cp .env.example .env
```

Open `analytics-api/.env` and fill in your MySQL port, user and password, your
`<dev_database>` as `MYSQL_DATABASE` (the **same** database as `MYSQL_DATABASE` in
`submission-api/.env`, or the dashboard stays empty) and your `<u3_test_database>` as
`MYSQL_TEST_DATABASE`.

- Keep `MYSQL_HOST=127.0.0.1` rather than `localhost`. `127.0.0.1` needs no name lookup and
  gives exactly one address, so an unreachable database is reported within the 5-second
  connect limit. `localhost` can give two addresses (`::1` and `127.0.0.1`), each with its own
  5-second wait, so a down database can take twice as long to report.
- Write the password in single quotes, as for the submission API. Values are used exactly as
  written; `${...}` is never expanded.
- `CORS_ORIGINS` is a comma-separated list of exact browser origins, `http://localhost:3000` by
  default. Each entry must be a plain origin (`http` or `https`, a host and an optional port,
  with no path or trailing slash); `*` is refused.
- `LOG_LEVEL` (optional) sets the level of the `analytics_api` logger: `CRITICAL`, `ERROR`,
  `WARNING`, `INFO` or `DEBUG` (any letter case); the default is `INFO`.
- The app refuses to start when a setting is missing or invalid. The last line of the error
  names the setting, never its value.
- `.env` is ignored by git. Never commit it. `.env.example` holds placeholders only.

### Install

From `analytics-api/`:

```bash
py -3.12 -m venv .venv              # macOS or Linux: python3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # macOS or Linux: .venv/bin/python
```

`requirements.txt` pins every package to the same versions as `submission-api/requirements.txt`.
The direct dependencies are listed in `requirements.in`.

### Start

From `analytics-api/`:

```bash
.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

The API listens on `127.0.0.1` only. It does not connect to MySQL at start, so it starts even
when the database is down; each request opens its own connection. The console shows one line
with the allowed CORS origins and uvicorn's access line for each request, for example
`127.0.0.1:52344 - "GET /api/analytics/feedback?filter=high HTTP/1.1" 200`. A 500 or 503
answer adds one `ERROR` line with the error type and MySQL code only.

### Quick check

In a second terminal:

```bash
curl -i http://127.0.0.1:8001/api/analytics/overall
```

It answers `200` with `{"average_rating": ..., "total_count": ...}`; `average_rating` is
`null` when there is no feedback yet. If MySQL is down it answers `503` with
`{"message":"Could not load the overall rating.","errors":[]}`.

### Tests and checks

The tests use only the database named by `MYSQL_TEST_DATABASE`. Before touching any database,
the run stops with an error if that name does not end in `_test` or equals `MYSQL_DATABASE`
(ignoring letter case). Each run then drops and recreates the `feedback` table in the test
database from `shared/schema.sql`. The suite includes timing tests with 10,000 rows and
failure tests that each wait a few seconds, so a full run takes about a minute.

From the repository root:

```bash
# all tests, with a coverage report (there is no coverage minimum)
analytics-api/.venv/Scripts/python -m pytest analytics-api/tests --cov=app --cov-report=term

# unit tests only (no database needed)
analytics-api/.venv/Scripts/python -m pytest analytics-api/tests/test_settings.py analytics-api/tests/test_analytics.py -q

# format and lint checks
analytics-api/.venv/Scripts/python -m black --check analytics-api
analytics-api/.venv/Scripts/python -m ruff check analytics-api
```

Before every pull request, also check that `git check-ignore analytics-api/.env` succeeds and
that `git diff --stat -- shared submission-api` is empty. To fix formatting and simple lint
findings, run `black .` and `ruff check --fix .` from `analytics-api/` with its virtual
environment.

### Security notes

- The MySQL admin account in `.env` is for local development only. The analytics API is kept
  read-only by its code alone. Before it is ever hosted, give it a MySQL user that holds only
  `SELECT` on the `feedback` table; the app works with such a user unchanged.
- There is no login. Only the browser origins in `CORS_ORIGINS` can read the answers.

## U1: React UI (`frontend/`, port 3000)

Two pages: "Give feedback" (`/feedback`) sends a feedback to the submission API, and
"Analytics" (`/analytics`) shows what the analytics API returns. The UI talks only to these two
APIs, never to the database.

### Prerequisites

- **Node.js 22.22 or newer in version 22, any version 24, or version 26 and newer**
  (`^22.22.0 || ^24.0.0 || >=26.0.0`). `node --version` shows yours.
- To use the pages, both APIs must be running. The UI's tests need neither the APIs nor a
  database.

### Install

From the repository root:

```bash
cd frontend
npm ci
```

`npm ci` installs exactly the versions in `package-lock.json`.

### Settings

From `frontend/`:

```bash
cp .env.example .env
```

| Setting | Meaning | Value in `.env.example` |
|---------|---------|-------------------------|
| `VITE_SUBMISSION_API_URL` | address of the submission API | `http://127.0.0.1:8000` |
| `VITE_ANALYTICS_API_URL` | address of the analytics API | `http://127.0.0.1:8001` |

- **Warning:** every `VITE_` value ends up in the page, where anyone who opens it can read it.
  Never put a password or any other secret in `frontend/.env`.
- Each value is `http` or `https`, a host and an optional port, and nothing after it: no path
  and no trailing slash. Starting or building the UI stops with an error that names the setting
  when a value is missing or invalid.
- Restart the UI after a change, because the settings are read when it starts.
- `.env` is ignored by git. Never commit it.

### Start

From `frontend/`:

```bash
npm run dev
```

Open `http://localhost:3000`, **not** `http://127.0.0.1:3000`. The browser treats these as two
different origins, and the APIs allow only the first one (`CORS_ORIGINS` in each API's `.env`).

The UI always uses port 3000. If the port is already in use, the start stops with an error
instead of moving to another port, which the APIs would refuse. Known limit: a program that
holds port 3000 on another local address, such as `127.0.0.1`, may not stop the start.

### Tests

From `frontend/`:

```bash
npm test                # all tests
npm run coverage        # all tests, with a coverage report (there is no coverage minimum)
```

The API calls are replaced in the tests, so no API, database or `frontend/.env` is needed.

### Checks before a pull request

From `frontend/`. A check that fails blocks the merge:

```bash
npm ci
npm run format:check    # npm run format fixes what it reports
npm run lint
npm run coverage
npm run build
npm audit --omit=dev    # packages that reach the browser
npm audit               # all packages
```

From the repository root, `git ls-files | grep -E '(^|/)\.env'` must list only `.env.example`
files, and `git check-ignore frontend/.env` must print the file name.

### Manual accessibility pass

Do this once before the pull request, with the UI and both APIs running, on both pages. Write
the results in the pull request.

| Check | How | Expected result |
|-------|-----|-----------------|
| Keyboard only | Put the mouse aside. Use Tab, Shift+Tab, Enter, Space and the arrow keys | The first Tab shows "Skip to main content". Every link, field, rating, filter and button can be reached and used, the focus ring is always visible, and nothing traps the focus |
| Screen reader | Windows Narrator or NVDA. Submit the empty form, then a valid one, then change the filter | Labels, field messages, "Submitting…", "Feedback submitted" and list changes such as "Showing 4 feedbacks, High" are read out |
| 200% and 400% zoom | Browser zoom, in a window about 1280 pixels wide | Text and controls stay usable, the analytics columns stack into one, and nothing scrolls sideways |

## End-to-end check

This check, done by hand, shows that all three parts work together. It uses its own database,
`<e2e_database>`, which nothing else uses. It never touches your development database or a test
database. `<e2e_database>` stands for a name you choose; write the real name only in the two
`.env` files. Install all three parts first, as described above.

**Prepare**

1. In your MySQL client, create the empty database, with your own name in place of the
   placeholder:

   ```sql
   CREATE DATABASE IF NOT EXISTS <e2e_database> CHARACTER SET utf8mb4;
   ```

2. Write down the current `MYSQL_DATABASE` value in `submission-api/.env` and in
   `analytics-api/.env`, then set both to `<e2e_database>`. The terminals you use must have no
   `MYSQL_DATABASE` environment variable, because it would win over `.env`: in Git Bash,
   `printenv MYSQL_DATABASE` must print nothing.
3. From `submission-api/`, run `.venv/Scripts/python -m app.create_schema`. Its message does not
   name the database, so check in your MySQL client that `<e2e_database>` now has a `feedback`
   table and that the table is empty.
4. Stop both APIs if they are running, then start each one in its own terminal, so that they
   read the new value. Start the UI in a third terminal with `npm run dev`.

**Check**

5. Open `http://localhost:3000`, not `http://127.0.0.1:3000`, and open the browser's developer
   tools at the Console tab.
6. Submit product "Phone X", a valid email such as `check@example.com`, rating 4 and comment
   "End-to-end check". "Feedback submitted" appears.
7. Open "Analytics". The first entry under "Recent" is that feedback with rating 4 and no email.
   The table shows "Phone X" with 1 feedback and the average 4.0.
8. The browser console shows no CORS error. A 404 for `favicon.ico` is harmless: the UI has no
   tab icon.

**Before a repeat run**

9. In your MySQL client, first confirm that the selected database is `<e2e_database>`
   (`SELECT DATABASE();`). Then empty only its `feedback` table: `DELETE FROM feedback;`

**Afterwards**

10. Put both `MYSQL_DATABASE` values back to what you wrote down in step 2, and restart both
    APIs.
