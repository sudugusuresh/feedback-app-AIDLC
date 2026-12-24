# NFR Design Questions: u2-submission-api

**Inputs:** `nfr-requirements/` (all six files, as approved with fixes R-01 to R-07), `functional-design/functional-spec.md` and `rules.md`, `inception/contract-design/contract-summary.md`, `inception/domain-design/components.md`.

Most of the design follows directly from the approved requirements. Two choices are still open.

## Q1. A stalled insert after the API has already answered 503

With `read_timeout=3`, the API stops waiting after 3 seconds and answers 503 (NFR6.3). MySQL does not know the client gave up: if the table was locked, the insert keeps waiting on the server and may be saved later, once the lock is released (requirements A9 allows this). Should the server be told to give up too?

A. Yes: right after connecting, set the session's `lock_wait_timeout` and `innodb_lock_wait_timeout` to 5 seconds. The API still answers 503 at 3 seconds; MySQL then abandons the waiting insert at 5 seconds, so a feedback the person was told failed is not saved minutes later. (Recommended)
B. No: rely on the 3-second client timeout only, and accept that the insert may be saved later (A9).
X. Other (please specify)

[Answer]: A

> Changed at the NFR Design gate (R-02): the server-side limit is 2 seconds, not 5, set while the connection opens; MySQL's lock-wait timeout (1205) answers 503.

## Q2. How the code is split into modules

A. Small modules by responsibility inside one package `submission-api/app/`: `settings.py` (reads `.env`), `validation.py` (BR1 to BR3, no FastAPI or database code), `storage.py` (connection, insert, error mapping), `errors.py` (ErrorResponse and handlers), `main.py` (app, CORS, route), plus `create_schema.py` for the schema command. Validation can then be tested without a database. (Recommended)
B. One `main.py` holding everything, plus the schema command.
X. Other (please specify)

[Answer]: A

## Settled without a question

These follow from the approved requirements and need no choice:

- **Errors inside CORS:** an error-catching middleware is added before `CORSMiddleware`, so CORS is the outermost layer and every 500 carries CORS headers (NFR2.2, R-07).
- **Connection failures:** every exception raised while opening the connection answers 503 (NFR9.1); errors after the connection is open map as BR5.1 and BR5.2 say.
- **Testability:** settings and the clock are FastAPI dependencies, so a test can point the port at a closed local port and back on the same app instance (NFR9.3), and replace the clock with a fixed UTC time (NFR8.1).
- **No pool, cache, retry or circuit breaker:** one connection per request, no automatic retry (BR4.4), local scale only (NFR6.4 to NFR6.6).
- **Logging:** Python's standard `logging`, plain text to the console, level from `.env` (NFR9.7); error lines carry path, error type and MySQL error code only (NFR9.4).
- **No metrics, tracing, dashboards or alerts:** local tool watched in its console (observability requirements).
