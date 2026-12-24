# Logical Components: u2-submission-api

**Inputs:**
- `nfr-requirements/tech-stack-decisions.md`, `security-requirements.md` and `reliability-requirements.md`;
- `functional-design/functional-spec.md` (W1 to W5);
- `inception/contract-design/contract-summary.md` (C1, C3, C5);
- answers in `nfr-design-questions.md` (Q1 = A, Q2 = A).

## Module layout (Q2 = A)

One Python package, `submission-api/app/`, split by responsibility. Imports run one way only, from top to bottom of this table, so there are no cycles.

| Module | Responsibility | Imports from the app | Never holds |
|--------|----------------|----------------------|-------------|
| `clock.py` | `Clock` type and `utc_now()`, the replaceable clock (NFR8.1) | none | anything else |
| `settings.py` | Reads `submission-api/.env` and the environment into one immutable `Settings`. It stops with an error naming any missing setting (BR6.2, NFR1.3), and refuses an empty `CORS_ORIGINS` or one containing `*` (NFR2.1). | none | FastAPI, database code |
| `validation.py` | Pure functions for BR1.2 to BR3.8. It takes the parsed JSON value and returns either a clean `FeedbackSubmission` or the ordered list of field errors. It also builds `product_key` (BR4.1). | none | FastAPI, database, settings |
| `storage.py` | `save(submission, settings, clock)` opens one PyMySQL connection, reads the clock after connecting, runs the single `INSERT` and closes the connection. It defines `StorageUnavailable` (503) and `StorageError` (500), each carrying the original class name and MySQL code. | `settings`, `clock`, `validation` (the `FeedbackSubmission` type) | FastAPI, request parsing |
| `errors.py` | The `ErrorResponse` and `FieldError` Pydantic models, the fixed messages, and the handlers that turn 404, 405, 422, `StorageUnavailable`, `StorageError` and unexpected errors into the standard shape (C5, BR5.5). Each 500 and 503 handler writes the error log line (observability-design.md). | `storage` (the exception classes only) | database calls |
| `main.py` | Sets up logging from `LOG_LEVEL` and logs the CORS origins. Builds the FastAPI app: the error-catching middleware, then `CORSMiddleware` (outermost), the handlers from `errors.py`, the `raw_body`, `get_settings` and `get_clock` dependencies, and the plain `def` route `POST /api/feedback`. The route receives `Settings` and the clock through dependencies and passes them to `storage.save`. | all of the above | business rules |
| `create_schema.py` | The create-schema command (W2). It runs `shared/schema.sql` against the main database and is safe to repeat (BR6.1). | `settings` | FastAPI |

Tests live in `submission-api/tests/`. `conftest.py` first checks the `_test` name guard (BR6.4, NFR4.4), then drops and recreates the test table from `shared/schema.sql`.

## Request path

```mermaid
flowchart LR
  B[Browser or test client] --> CORS[CORSMiddleware - outermost]
  CORS --> ERR[Error-catching middleware]
  ERR --> RB[raw_body - async dependency]
  RB --> R[Route POST /api/feedback - plain def, thread pool]
  R --> V[validation.py]
  R --> S[storage.py]
  S --> C[clock.py]
  S --> DB[(MySQL feedback table)]
```

Text version: a request passes the CORS layer, then the error-catching layer. The async dependency reads the body, and the route runs in the thread pool. The route calls validation and, if the input is valid, storage. Storage connects, reads the clock once, and writes to MySQL.

## Failure domains and blast radius

| Failure | Contained in | Effect on the caller | Effect beyond |
|---------|--------------|----------------------|---------------|
| Bad request | `validation.py` | 422 with field errors | None; no connection is opened (NFR6.2). |
| MySQL unreachable, wrong password, unknown database, missing login library | `storage.py`, connect step | 503 | None; the next request tries again (NFR9.3). |
| Insert blocked by a lock | `storage.py`, insert step | 503 after about 2 s (MySQL error 1205) | MySQL abandons the insert, so it is never saved later (reliability-design.md). |
| Connection lost, or the server stops answering | `storage.py`, insert step | 503 after 3 s at most | The row may or may not be saved (A9). |
| Missing table, deadlock, other database error | `storage.py`, insert step | 500 | None. |
| Bug in any module | error-catching middleware | 500, with CORS headers | None. |

No state is shared between requests, and database work runs in the thread pool, so one failing or stalled request never blocks another.

## Shared resources

- **MySQL `feedback` table.** Only this unit writes it, and u3-analytics-api reads it (contract C3). This unit owns the schema through `shared/schema.sql`.
- **`shared/examples/`.** Read by this unit's tests and by u1-frontend-ui's tests (contract C4).
- No cache, queue or file storage.
