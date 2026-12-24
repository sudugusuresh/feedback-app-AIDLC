# Code Summary: u2-submission-api

**Inputs:** `code-generation-plan.md` (approved, 14 of 14 steps ticked), `unit-test-instructions.md`, and the functional, NFR and infrastructure designs of this unit.

## Files created or modified

| Path | What it is |
|------|------------|
| `.gitignore` | Root ignore file. A U2 block was added below the AI-DLC block for `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `.coverage` and `htmlcov/` (Step 1, at the person's request). |
| `README.md` | New root README holding U2's sections: prerequisites, database SQL with placeholder names, `.env`, install, create-schema, start, quick check, tests, `verify.sh`, the shared-file rule, rollback, and hosting notes. |
| `scripts/verify.sh` | The local pipeline: secrets check, `black --check`, `ruff check`, then pytest with coverage. |
| `shared/schema.sql` | `CREATE TABLE IF NOT EXISTS feedback` with the C3 columns, the `idx_feedback_product_key` index and the rating CHECK. |
| `shared/examples/*.json` | The four C4 example files, checked against `shared/examples/README.md`. |
| `submission-api/requirements.in`, `requirements.txt` | The 10 direct dependencies; `requirements.txt` pins all 36 packages with `==` (from `pip freeze`). |
| `submission-api/pyproject.toml` | Configuration for Black, Ruff and pytest. |
| `submission-api/.env.example` | Placeholder settings, with notes on the development and test database names. |
| `submission-api/app/` | `clock.py`, `settings.py`, `validation.py`, `storage.py`, `errors.py`, `main.py`, `create_schema.py` |
| `submission-api/tests/` | `conftest.py`, `test_schema.py`, `test_settings.py`, `test_storage.py`, `test_validation.py`, `test_shared_examples.py`, `test_api.py` |

`submission-api/.env` holds the person's own values. It is ignored by Git and was not written by the build.

**Database changes:**
- The development and test databases named in `.env` were created if missing.
- The `feedback` table was created in the development database by `create_schema`.
- The test table is dropped and recreated on each test run.

## Key implementation decisions

- **Request handling:** an async `raw_body` dependency reads the body, and the route itself is a plain `def`, so database work runs in the thread pool (NFR Design R-01).
- **Database connection:** PyMySQL opens with `connect_timeout=5`, `read_timeout=3`, `write_timeout=3` and `autocommit`. `init_command` sets the session lock waits to 2 s.
- **Error mapping:** any connect-phase error, codes 2006 and 2013, and code 1205 answer 503. Every other error answers 500.
- **CORS:** the error-catching middleware sits inside `CORSMiddleware`, so a 500 also carries CORS headers.
- **Disabled endpoints:** `/docs` and `/openapi.json` are turned off, so every path other than `/api/feedback` answers 404 (BR1.5).
- **Exception names:**
  - The base exception is `StorageFailureError`, and invalid input raises `InvalidSubmissionError`, to follow Ruff's naming rule N818.
  - `StorageUnavailable` and `StorageError` keep the names the design gives them.
- **Ruff configuration:** `fastapi.Depends` is declared an immutable call, the usual setting for FastAPI.

## Test coverage summary

- **Results:** 215 tests passed, 0 failed, 0 skipped. Many of them are parametrized per shared example.
- **Coverage:** 96% overall.

  | Module | Coverage |
  |--------|----------|
  | `validation` | 100% |
  | `settings` | 97% |
  | `main` | 96% |
  | `errors` | 93% |
  | `storage` | 93% |
  | `create_schema` | 89% |
  | `clock` | 80% |

  There is no floor; coverage is only reported.
- **Quality targets met by tests:**
  - with 10,000 rows, one POST takes under 1 s;
  - 4xx answers take under 100 ms with the database port closed;
  - a closed port and a stalled insert each answer 503 within 8 s;
  - while one insert is stalled, a second request is answered within 1 s;
  - 5 parallel POSTs save 5 rows;
  - a 4-second table lock answers 503 (1205), and no row is saved afterwards;
  - log lines hold only the error class and code.
- **`scripts/verify.sh`:** passed, exit 0.
- **README steps:** followed by hand.
  - The quick check (`{}`) returned 422.
  - The optional `README test` submission returned 201, and its `DELETE` removed it.
- **Warning:** one deprecation warning from Starlette about using `httpx` with `TestClient`. It is harmless, and nothing was changed because the plan doesn't name a replacement.

## Tests written but not executed

- None of the 215 tests were left unrun.
- The **failure paths of the secrets check in `verify.sh`** were first left unrun. They are now tested in a sandbox repository with a fake password (see the follow-up fixes).

## Follow-up fixes after approval (review R-01 to R-06)

The person approved the build and asked for these fixes before pushing:

| Finding | Change |
|---------|--------|
| R-01 | `tests/test_guard.py`, 13 tests. The `_test` guard refuses a name without `_test`, a test name equal to the main name, and a missing name, before any connection opens (`pymysql.connect` is replaced and must never be called). `conftest.py` gained `session_stop_message`; its behaviour is unchanged. |
| R-02 | A lone surrogate anywhere in the body gets the existing invalid-JSON 422, with no new message. |
| R-03 | NaN, Infinity and bodies that are not UTF-8 get the same invalid-JSON 422. A rating number longer than 100 digits gets the normal rating message. A UTF-8 byte-order mark at the start is skipped, as before. |
| R-04 | `.env` is read with `interpolate=False`. README and `.env.example` tell the person to put the password in single quotes. |
| R-05 | README documents `LOG_LEVEL`. The traceability file gained NFR1.5, NFR9.7 and NFR9.8, and BR1.4 now points to `validation.py`. |
| R-06 | The real database names were removed from this summary. |
| `verify.sh` failure paths | `tests/test_verify_script.py`, 5 tests, runs in a throwaway Git repository with a fake password. A tracked `.env` fails the check, and so does the password in a tracked or addable file. The password is never printed. The clean case passes. `verify.sh` gained an optional `VERIFY_PYTHON` variable and reads the password with `interpolate=False`. |

**After the fixes:**
- 276 tests passed, with 96% coverage.
- `scripts/verify.sh` passed (exit 0).
- In one earlier run, the closed-port timing test took about 22 s against its 8 s limit and failed. It passed in every later run.

## Known points for later (no change now)

Recorded at the person's request on 2026-12-24.

- **The closed-port recovery test failed once on timing.** `test_closed_port_gives_503_then_the_same_app_recovers` took about 22 s against its 8 s limit in one run. It passed in every later run. If it fails again, find the cause instead of raising the limit.
- **Test failure output shows connection settings.** When a test fails, pytest prints the settings, which include the MySQL user and the test database name. The password is never shown.

## Deviations from the plan

1. **Build order:** `settings.py` and `clock.py` were written in Step 4, because `conftest.py` needs them. `validation.py` was written in Step 7, because `storage.py` imports `FeedbackSubmission`. Their tests still ran in their own steps.
2. **Exception names:** the base storage exception and the 422 exception were renamed to satisfy Ruff N818. The names the design gives are kept.
3. **Wider secrets search:** `verify.sh` also searches untracked files that Git would add, not only tracked ones. This catches the password before a commit.
4. **Unit tests run without MySQL:** the `_test` name guard runs on every run, but only integration tests create or reset the test table.
5. **`/docs` and `/openapi.json` disabled:** this follows BR1.5.
6. **One `sed -i` edit:** the developer once used `sed -i` to rename a helper in `conftest.py`, against the build's file rules. The result was checked and is correct.
