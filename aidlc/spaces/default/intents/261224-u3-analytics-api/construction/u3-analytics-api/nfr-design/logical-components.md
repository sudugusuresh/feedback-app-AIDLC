# Logical Components: u3-analytics-api

**Inputs:**
- `nfr-requirements/tech-stack-decisions.md`, `security-requirements.md`, `reliability-requirements.md` and `performance-requirements.md`;
- `functional-design/functional-spec.md` (WF1 to WF7);
- `inception/contract-design/contract-summary.md` (C2, C3, C5);
- the answer in `nfr-design-questions.md` (Q1 = A).

## Module layout

There is one Python package, `analytics-api/app/`, laid out like Unit 2's (person's instruction). This unit imports no code from `submission-api/` (NFR1.7). Imports run one way only, from the top of this table to the bottom, so there are no cycles.

| Module | Responsibility | Imports from the app | Never holds |
|--------|----------------|----------------------|-------------|
| `settings.py` | <ul><li>Reads `analytics-api/.env` (no `${...}` expansion) and the environment into one immutable `Settings`. Its setting names are the same as Unit 2's: `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`, `MYSQL_TEST_DATABASE`, `CORS_ORIGINS` and `LOG_LEVEL`.</li><li>Checks every value as the WF6 table says, including the format of each `CORS_ORIGINS` entry (NFR2.1). On a bad value it raises `SettingsError` with a message that never holds the value (NFR9.13).</li><li>`with_host`, `with_port`, `with_password` and `with_database` each return a changed copy, which the tests use through `app.dependency_overrides` without editing `.env` (reliability-design.md, Test seams).</li></ul> | none | FastAPI, database code |
| `analytics.py` | Pure functions, with no input or output: <ul><li>`parse_filter` (BR2.2);</li><li>`product_ratings(rows)`: grouping, count, sum, display name and order (BR1.1 to BR1.4);</li><li>`overall_rating(total, count)` (BR2.1);</li><li>`round_half_up_tenths(total, count)` (BR3.1);</li><li>`format_created_at` (BR3.2).</li></ul> | none | FastAPI, database, settings |
| `storage.py` | <ul><li>`open_connection(settings)`, with the agreed limits.</li><li>The three read functions, `read_product_rows`, `read_totals` and `read_feedback_list(filter)`. Each opens a connection, runs its one fixed `SELECT` and always closes the connection.</li><li>The exceptions `StorageUnavailable` (503) and `StorageError` (500). Each carries only the original error's class name and its MySQL code.</li></ul> | `settings` | FastAPI, business rules |
| `errors.py` | <ul><li>The `ErrorResponse` Pydantic model and each endpoint's fixed messages.</li><li>The handlers that turn 400, 404, 405, `StorageUnavailable`, `StorageError` and unexpected errors into the standard shape (C5, BR5.6).</li><li>The log line for each 4xx and 5xx answer (observability-design.md).</li></ul> | `storage` (the exception classes only) | database calls |
| `models.py` | Pydantic models for the three success bodies, with exactly the contract's fields (C2, NFR3.5). | none | logic |
| `main.py` | <ul><li>Loads the settings when the module is imported, as Unit 2 does.</li><li>Sets up logging from `LOG_LEVEL`.</li><li>Builds the FastAPI app: the docs pages off and `redirect_slashes=False`; the error-catching middleware, then `CORSMiddleware` as the outermost layer; the handlers from `errors.py`; and three plain `def` routes. Each route calls `storage` and then `analytics`, and returns a model.</li></ul> | all of the above | SQL text |

The tests live in `analytics-api/tests/`:
- `conftest.py` checks the `_test` guard (BR6.4) and then drops and recreates the test table from `shared/schema.sql`. It also provides the statement-capture fixture (security-design.md) and the app built for the test database.
- `stubs.py` holds the stub MySQL servers (reliability-design.md).

## Build, test and run files

| File | Purpose | Requirement |
|------|---------|-------------|
| `tests/conftest.py`, `tests/stubs.py`, `tests/test_*.py` | The pytest suite: everything in WF7 step 6, the ordering, rounding, `created_at` and filter rules, and the empty-data answers. `test_timing.py` holds the five timing tests. | NFR4.1, NFR4.6 |
| `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage]`) | `pytest --cov=app` reports coverage, with no `fail_under`. | NFR4.2 |
| `tests/conftest.py` fixtures | The `_test` guard, then drop and recreate the table from `shared/schema.sql` once per run. An autouse fixture empties the table before each test, except in `test_timing.py`. | NFR4.3 |
| `requirements.in`, `requirements.txt` | Direct dependencies, and every package pinned `==` to Unit 2's versions. | NFR4.5 |
| Root `README.md`, U3 section | Setup and run steps from a clean checkout: <ul><li>this unit's own test database;</li><li>`.env` from `.env.example`;</li><li>why the host is `127.0.0.1`;</li><li>install;</li><li>the uvicorn start command;</li><li>the tests.</li></ul> | NFR5.1 |
| `analytics.format_created_at` | `datetime.isoformat(timespec="microseconds")`, then trailing fractional zeros are removed, the `.` is removed when nothing is left after it, and `Z` is added. | NFR8.1 |
| `pyproject.toml` (`[tool.black]`, `[tool.ruff]`) | The same settings as Unit 2. `black --check .` and `ruff check .` run before each pull request. | NFR10.1 |
| All modules | snake_case naming, type hints on public functions, and Pydantic models for the answer bodies. | NFR10.2 |

## Request path

```mermaid
flowchart LR
  B[Browser or test client] --> CORS[CORSMiddleware - outermost]
  CORS --> ERR[Error-catching middleware]
  ERR --> R[Route GET /api/analytics/... - plain def, thread pool]
  R --> S[storage.py - one connection, one SELECT, close]
  S --> DB[(MySQL feedback table - read only)]
  R --> A[analytics.py - pure rules]
  R --> M[models.py - answer shape]
```

Text version:
1. A request passes the CORS layer, then the error-catching layer.
2. The route runs in the thread pool. It asks `storage` for rows, and `storage` opens one connection, runs one `SELECT` and closes the connection.
3. The route turns the rows into the answer with `analytics`, and `models` fixes the answer's shape.

## Failure domains and blast radius

| Failure | Contained in | Effect on the caller | Effect beyond |
|---------|--------------|----------------------|---------------|
| Bad `filter` | `analytics.parse_filter` | 400. No connection is opened. | None |
| Unknown path, trailing slash, docs pages | routing | 404 | None |
| Write method on an analytics path | routing | 405. Nothing is read or written. | None |
| MySQL unreachable, silent, wrong password, unknown database | `storage.open_connection` | 503 | None. The next request tries again (NFR9.7). |
| Lock wait runs out (1205), connection lost (2006, 2013), query stalls | `storage`, read step | 503 | None. Only reads are involved. |
| Missing table, or any other database error | `storage`, read step | 500 | None |
| Bug in any module | error-catching middleware | 500, with CORS headers | None |

## Shared resources

| Resource | Shared with | Isolation |
|----------|-------------|-----------|
| The MySQL server and the `feedback` table | Unit 2 (the owner and only writer) | This app only reads. Its connections are separate and short-lived. It reads under `autocommit`, so it holds no locks that would block Unit 2's inserts. |
| The MySQL admin account | Unit 2 | Only the code keeps this app read-only (security-requirements.md). |
| `shared/schema.sql` | Unit 2 | Read only, by the tests (NFR1.7). |
| The test database | none | This unit has its own test database. The README says each unit needs one (NFR4.4). |
