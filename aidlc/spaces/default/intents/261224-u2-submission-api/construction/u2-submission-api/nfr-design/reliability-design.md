# Reliability Design: u2-submission-api

**Inputs:**
- `nfr-requirements/reliability-requirements.md` (NFR8.1, NFR9.1 to NFR9.3, NFR9.5, NFR9.6) and `performance-requirements.md` (NFR6.3);
- `functional-design/functional-spec.md` (W1, W2) and `rules.md` (BR4.3, BR4.4, BR5.1 to BR5.5, BR6.1);
- `inception/contract-design/contract-summary.md` (C5);
- answer Q1 = A in `nfr-design-questions.md`, changed at the gate (R-02) to a 2-second server limit.

## Saving one submission

1. **Open the connection** with `connect_timeout=5`, `read_timeout=3`, `write_timeout=3`, `autocommit=True`, `charset="utf8mb4"` and `init_command="SET SESSION lock_wait_timeout = 2, innodb_lock_wait_timeout = 2"`. PyMySQL runs `init_command` inside `connect()`, so setting the session limits is part of opening the connection (R-04).
2. **Read `created_at`** once from the clock the route passed in (BR4.3).
3. **Run the one `INSERT`** with bound values. Autocommit saves it in that same statement, so a partial row can never remain (NFR9.5).
4. **Close the connection** in a `finally` block, whatever happened.

## Why the server gives up at 2 seconds (Q1 = A, R-02)

The client stops waiting at 3 s. MySQL cannot tell that the client has gone, so without its own limit a blocked insert could still be saved after the person was told it failed. Both settings are needed: `lock_wait_timeout` covers table and metadata locks (for example `LOCK TABLES`), and `innodb_lock_wait_timeout` covers row locks.

At 2 s, below the client's 3 s, MySQL gives up first and answers error 1205, which this unit maps to 503 (BR5.1). The insert is then never saved later. The 3-second client timeout remains as the backstop for a server that stops answering altogether. In that case the feedback may or may not have been saved, which requirement A9 allows.

## Error mapping

`storage.py` defines `StorageUnavailable` (503) and `StorageError` (500). Each carries the original exception's class name and the MySQL error code, when there is one, for the log line (observability-design.md).

| Where it fails | Exception | Raised as | Answer |
|----------------|-----------|-----------|--------|
| Step 1: opening the connection, including login and `init_command` | Any exception at all, for example wrong password (1045), unknown database (1049), too many connections (1040), unreachable host (2003), or `cryptography` missing | `StorageUnavailable` | 503 (NFR9.1) |
| Step 3 | `pymysql.err.OperationalError` with code 2006 or 2013 (server gone, lost connection, read timed out), or any PyMySQL error with code 1205 (lock-wait timeout) | `StorageUnavailable` | 503 |
| Step 3 | Any other database error, for example a missing table (1146) or a deadlock (1213) | `StorageError` | 500 |
| Anywhere else | Any unexpected exception | caught by the error-catching middleware | 500 |

`errors.py` turns both storage exceptions into the C5 answer "Feedback could not be saved, try again later.", with `errors: []`. Handlers replace the framework's own 404, 405 and validation answers with the same shape (NFR9.2).

## Recovery

- **No retry and no circuit breaker.** Retrying an insert whose fate is unknown could save it twice (BR4.4). Each request tries once, and the person can submit again.
- **Self-healing.** No connection outlives its request, so once MySQL is back the next request succeeds without a restart (NFR9.3).
- **The app starts without MySQL.** Nothing connects at start-up; only the settings are checked.

## Time and schema

- **UTC clock (NFR8.1).** `clock.utc_now()` returns `datetime.now(timezone.utc)`. The route gets it through the `get_clock` dependency and passes it to `storage.save`, which calls it after connecting (BR4.3). Tests override the dependency with a fixed UTC time. The value is stored without a time zone, to the microsecond, in the `DATETIME(6)` column (contract C3).
- **Idempotent schema (NFR9.6).** `create_schema.py` runs `shared/schema.sql`, which uses `CREATE TABLE IF NOT EXISTS`, so an existing table and its rows are left untouched.

## Checks

| Requirement | Test |
|-------------|------|
| NFR9.1 | A closed local port and a wrong password each answer 503 within 8 s. A missing table answers 500. |
| NFR9.5 and Q1 | A second connection holds `LOCK TABLES feedback WRITE` for 4 s. The POST answers 503. The lock is released, and the test then checks that no row with the posted comment was saved. |
| NFR9.2 | The 404, 405, 422, 500 and 503 bodies have exactly `message` and `errors`. |
| NFR9.3 | On one app instance: the port setting at a closed local port gives 503; set back to the test database, the same request gives 201. |
| NFR8.1 | The clock is overridden with a fixed UTC time, and the stored `created_at` equals it. |
| NFR9.6 | `create_schema` runs twice over existing rows, and the row count is unchanged. |
