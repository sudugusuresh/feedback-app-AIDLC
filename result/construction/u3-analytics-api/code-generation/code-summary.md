# Code Summary: u3-analytics-api

The Feedback Analytics API: a read-only FastAPI app on `127.0.0.1:8001` with three GET endpoints (`/api/analytics/products`, `/api/analytics/overall`, `/api/analytics/feedback?filter=recent|high|low`), reading the `feedback` table that Unit 2 owns.

## Files created or modified

Created under `analytics-api/`:

| File | Purpose |
|---|---|
| `requirements.in` | The 10 direct dependencies |
| `requirements.txt` | Pins, identical to `submission-api/requirements.txt` |
| `pyproject.toml` | Black and Ruff settings as in Unit 2; pytest `testpaths`/`pythonpath`; coverage with no `fail_under` |
| `.env.example` | Placeholder names, `MYSQL_HOST=127.0.0.1` (NFR6.5) |
| `app/__init__.py` | Package marker |
| `app/settings.py` | `.env` loading with `dotenv_values(interpolate=False)`, validation, CORS origin parsing, `LOG_LEVEL`; frozen `Settings` with `with_host/with_port/with_password/with_database` |
| `app/storage.py` | One PyMySQL connection per request, the three fixed statements, error mapping to 503 / 500, close exactly once |
| `app/analytics.py` | Grouping, product order, whole-number half-up rounding, `created_at` formatting |
| `app/models.py` | Closed Pydantic response models, no email field |
| `app/errors.py` | Standard error shape `{message, errors: []}`, per-endpoint messages, log lines with error type and MySQL code only |
| `app/main.py` | `create_app`, docs off, `redirect_slashes=False`, error middleware inside, `CORSMiddleware` outermost |
| `tests/__init__.py`, `tests/conftest.py` | `_test` guard, `use_settings` override, statement capture on `Connection.query` during requests |
| `tests/stubs.py` | `SilentServer`, `StallingServer`, `DroppingServer` recording the step reached |
| `tests/test_guard.py` (7) | Runner guard |
| `tests/test_settings.py` (39) | Settings, CORS parsing, refused starts in subprocesses |
| `tests/test_storage.py` (16) | Error mapping, stubs, 1205 lock test, close exactly once |
| `tests/test_analytics.py` (30) | Rounding, grouping, ordering, time format |
| `tests/test_api.py` (43) | Endpoint shapes, filters, 400/404/405/500/503, CORS headers on every status, read-back of AC1.1.5 and AC1.3.5 |
| `tests/test_readonly.py` (22) | Exact statement per endpoint, `SELECT *` ban, whole-word ban list, checker self-test |
| `tests/test_timing.py` (5) | 10,000 rows filled once, five calls each under 1 s |

Modified: `README.md`, with one U3 section added at the end (126 lines added, 0 removed). Nothing under `shared/` or `submission-api/` changed (`git diff` empty). `analytics-api/.env` exists, is git-ignored, and was filled by the person.

## Key implementation decisions

- There is no connection pool. Each request opens one connection and closes it exactly once, as in Unit 2. The timeouts are connect 5 s, read 3 s and write 3 s, and the session lock waits are 2 s.
- A connect-phase error, or MySQL code 1205, 2006 or 2013, gives 503 `StorageUnavailable`. Any other `MySQLError` gives 500.
- Averages use exact integer arithmetic: `tenths = (20*total + count) // (2*count)`.
- The read-only proof runs inside the shared `client` fixture, so every endpoint test checks the statements the app sends, not only `test_readonly.py`.

## Test coverage summary

The command is `analytics-api/.venv/Scripts/python -m pytest analytics-api/tests --cov=app --cov-report=term`. It gives **162 passed, 0 failed** in about 60 s, with one Starlette TestClient deprecation warning, the same as Unit 2.

Coverage is **97%** (342 statements, 9 missed): analytics 98%, errors 93%, main 98%, models 100%, settings 98%, storage 98%. There is no floor, by team practice.

Black `--check` and Ruff are both clean.

Measured times:
- The silent server and the stalled query each answer 503 in about 3.1 s.
- The closed port answers 503 in about 2.1 s.
- The lock test sees code 1205 in at least 1.5 s and under 3 s.
- Each 10,000-row call takes under 1 s.

The by-hand README run against the main database, with GET only, gave 200 on every endpoint, 400 for `filter=bad`, and empty answers because the table is empty.

## Tests written but not executed

None. Every test was run. There is no CI in this project, so the suite runs locally only.

## Deviations from the plan

1. **Settings code came earlier.** `app/settings.py` was written in Step 3, not Step 5, because `conftest.py` needs the loader. Its tests still came after it, in Step 6.
2. **Three refused-start tests ran later.** They start the real app, so they ran in Step 10 once `app.main` existed. In Step 6 they were skipped with `-k "not refused_start"`.
3. **Closing a lost connection does not fail.** PyMySQL 1.2.4 does not raise on `close()` after a lost connection. That test now asserts one close and no log line. A separate test forces `close()` to raise and checks the DEBUG line. NFR6.8 is unchanged.
4. **Request marking uses a wrapper.** The statement capture marks requests with a wrapper around the app instead of middleware added to it, because Starlette refuses middleware after start-up. The behaviour is the same as designed.
5. **Naming and behaviour notes:**
   - The function is `read_feedback_list(settings, filter_name)`, which avoids the built-in name `filter`.
   - `read_totals` returns `(total, count)`.
   - An empty `MYSQL_PASSWORD` is allowed, as the WF6 settings table says; Unit 2 refuses it.
   - HEAD and non-preflight OPTIONS requests answer 405.
6. **No new data.** No data-model element was added.
