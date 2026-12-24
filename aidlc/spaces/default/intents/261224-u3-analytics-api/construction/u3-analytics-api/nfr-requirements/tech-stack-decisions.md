# Tech Stack Decisions: u3-analytics-api

**Inputs:**
- `inception/requirements-analysis/requirements.md` (Constraints: Python FastAPI and MySQL; NFR4, NFR5, NFR8, NFR10);
- team practices (Testing Posture, Deployment and Code Style in `team.md`; ADR-003: two separate FastAPI apps);
- `inception/units-generation/unit-of-work.md` (U3 notes);
- `construction/u3-analytics-api/functional-design/functional-spec.md` and `rules.md`;
- Unit 2's committed code and `submission-api/requirements.txt` on `main`, which are read for consistency and never imported;
- the person's instructions for this unit (follow Unit 2's decisions wherever they apply);
- answers in `nfr-requirements-questions.md`: Q1 = A (an automated timing test), Q2 = A (one connection per request, as in Unit 2; changed from B at the approval gate), Q3 = A (Unit 2's pins), Q4 = A (access log kept). Q5 no longer applies.

## Decisions

| Area | Decision | Why | Alternatives rejected |
|------|----------|-----|-----------------------|
| Language | Python 3.12 or newer (`requires-python = ">=3.12"`) | Person's instruction; the same as Unit 2 | none |
| Web framework | FastAPI with plain `def` endpoints, served by uvicorn on `127.0.0.1:8001`, in its own folder `analytics-api/` with its own `pyproject.toml`, virtual environment, settings, error handling and CORS (ADR-003). The package is `app`, with the same module layout as Unit 2 (`main.py`, `settings.py`, `errors.py`, `storage.py`, plus the analytics query module). | Person's instruction; ADR-003 | `async def` with an async driver: more complexity for no gain at local scale |
| Response models | Pydantic models for every success body and the error body (team Code Style). The only input is the `filter` query value, which is read and checked by BR2.2 (the first value is used, and anything else gives 400 with the fixed message), not by FastAPI's automatic checking, whose 422 body differs from C5. | C2 and C5 fix the status and the message | FastAPI `Literal` query parameter: it answers 422, not the contract's 400 |
| MySQL driver | PyMySQL, with `connect_timeout=5`, `read_timeout=3`, `write_timeout=3`, `autocommit=True`, `charset="utf8mb4"`, and the session lock waits of 2 s set by `init_command` (NFR6.5). | Person's instruction; the same as Unit 2 | mysql-connector-python; SQLAlchemy |
| Connections | One PyMySQL connection per request, opened when the request needs the database and closed in a `finally` block whether it succeeded or failed, the same as Unit 2 (Q2 = A, BR6.3, NFR6.5). Nothing is opened at start, so the app starts without the database (NFR9.1), and nothing is kept between requests, so it recovers by itself (NFR9.7). | Person's choice at the approval gate; simplest recovery; the same as Unit 2 | A connection pool (first chosen as Q2 B, then removed by the person) |
| Database | MySQL 8.0.16 or newer, `utf8mb4`, the `feedback` table from `shared/schema.sql`, which is read only (ADR-008) | Unit 2 owns the table; person's instruction not to edit `shared/` | none |
| Decimal maths | Averages are exact and rounded half up to one decimal (BR3.1), never through `float`, Python's `round()` or SQL's `AVG`. **overall:** the query returns the whole-number `COUNT(*)` and `SUM(rating)`. **products:** the query returns one row per feedback (NFR6.3), and the app sums the whole-number ratings per group in Python. In both cases the app turns the sum and the count into Python `int` values and rounds with exact whole-number arithmetic, `floor((20 * total + count) / (2 * count))` tenths. This gives the same result as `Decimal` `ROUND_HALF_UP`. NFR Design replaced the earlier `quantize` wording at the reviewer's suggestion (R-10), and performance-design.md has the details. | Person's instruction (half up). MySQL's `AVG` keeps only 4 decimal places, so with thousands of rows a true 2.24997 would come back as 2.2500 and round to the wrong tenth. `round()` rounds half to even | `AVG` with rounding in Python (the 4-place error above); `ROUND()` in SQL (its rule differs between exact and approximate types) |
| Time format | `created_at` (stored as UTC `DATETIME(6)`) is sent as ISO 8601 with `Z`, with trailing fractional zeros dropped (BR3.2, NFR8). | Contract C2 and Functional Design Q2 | none |
| Settings | The settings are those in `functional-spec.md` WF6, including the optional `LOG_LEVEL`, which works as in Unit 2 (NFR9.14). Read from `analytics-api/.env` with `python-dotenv`'s `dotenv_values(..., interpolate=False)`, so `${...}` is never expanded (BR6.1). Real environment variables win over the file, as in Unit 2. A committed `analytics-api/.env.example` holds placeholders. | Person's instruction; NFR1 | `pydantic-settings`: an extra package Unit 2 does not use |
| CORS | FastAPI's `CORSMiddleware` with origins from settings, methods GET and OPTIONS, no credentials. Unexpected errors are turned into the standard 500 inside the CORS layer by a middleware added before it, as in Unit 2 (NFR2.2). | Contract CORS rules; same pattern as Unit 2 | An app-wide exception handler alone: its 500 can lack CORS headers |
| API docs | `docs_url=None`, `redoc_url=None`, `openapi_url=None` and `redirect_slashes=False`, as in Unit 2 (BR5.3). | Functional Design R-04 | none |
| Server | uvicorn started with `--host 127.0.0.1 --port 8001`, with the access log on (NFR1.6, Q4 = A) | Person's instruction | `0.0.0.0` |
| Tests | pytest with FastAPI's `TestClient` and pytest-cov (reported, no floor), against this unit's own `_test` database (BR6.4). The table is dropped and recreated from `shared/schema.sql` after the guard passes. Statements are captured by a wrapper the tests install on PyMySQL's `Connection.query`, which every statement passes through (NFR3.4). The three timed 503 tests of NFR6.6 use small local stub servers built with the standard library's `socket` module, which the test starts and stops. The timing test of NFR6.1 runs in the same suite. | Team Testing Posture; Q1 = A | A mocking library: not needed |
| Formatting and linting | Black and Ruff, configured in `analytics-api/pyproject.toml` with the same settings as Unit 2, run locally before each pull request | Team Code Style | none |
| Dependency versions | Direct dependencies in `analytics-api/requirements.in`. Every package, direct and indirect, is pinned with `==` in the committed `analytics-api/requirements.txt`, using **exactly the versions in `submission-api/requirements.txt`** (Q3 = A). This unit needs no package beyond Unit 2's, so the two files list the same versions. A version changes only on purpose, in a pull request. | Q3 = A; the person's "pin all packages" | Latest versions (Q3 B) |

### Direct dependencies (`requirements.in`)

| Package | Why |
|---------|-----|
| `fastapi` | Web framework |
| `uvicorn` | Server |
| `pymysql` | MySQL driver |
| `cryptography` | Lets PyMySQL log in to MySQL 8's default `caching_sha2_password` account (person's instruction) |
| `python-dotenv` | Reads `analytics-api/.env` without expansion |
| `pytest` | Tests |
| `pytest-cov` | Coverage report (no floor) |
| `httpx` | Needed by FastAPI's `TestClient` |
| `black` | Formatter |
| `ruff` | Linter |

## Requirements

| ID | Requirement |
|----|-------------|
| NFR4.1 | A pytest suite with `TestClient` covering everything listed in `functional-spec.md` WF7 step 6: the guard, statement capture, read-back, shapes, errors, CORS, 405, 404, 503 and 500. It also covers the ordering and tie-break rules (BR1.4, BR2.3), the rounding cases (BR3.1, for example an average of 2.25 shown as `"2.3"` and 2.35 as `"2.4"`), the `created_at` format (BR3.2), the filter rules (BR2.2), and the empty-data answers (BR2.5). |
| NFR4.2 | Coverage is reported with pytest-cov. No minimum applies, and coverage never fails a run (team practices). |
| NFR4.3 | The suite runs against this unit's own `_test` database. The test table is recreated at the start of each run and emptied before each test (BR6.4). The suite stays green before the pull request merges. |
| NFR4.5 | Every package is pinned with `==` in the committed `analytics-api/requirements.txt`, using the versions Unit 2 pinned (Q3 = A). |
| NFR4.6 | The timing test of NFR6.1 is part of the normal suite, so it runs before every merge. |
| NFR5.1 | The README's U3 section explains, from a clean checkout: create this unit's own test database; fill in `analytics-api/.env` from `.env.example`; install with `pip install -r requirements.txt` into a virtual environment; start the app with `uvicorn app.main:app --host 127.0.0.1 --port 8001`; run the tests. It also says that the table comes from Unit 2's create-schema command, and that each unit needs its own test database (person's instruction). It explains why the MySQL host should be `127.0.0.1` rather than `localhost` (performance-requirements.md, Known limit). |
| NFR8.1 | `created_at` is returned as ISO 8601 UTC with `Z` and no trailing fractional zeros, for example `2026-12-24T09:15:00Z` or `2026-12-24T09:15:00.25Z` (BR3.2). |
| NFR10.1 | Python code passes `black --check` and `ruff check` with the configuration in `analytics-api/pyproject.toml`. |
| NFR10.2 | Snake_case naming, type hints on public functions, and Pydantic models for answer bodies (team Code Style). |
