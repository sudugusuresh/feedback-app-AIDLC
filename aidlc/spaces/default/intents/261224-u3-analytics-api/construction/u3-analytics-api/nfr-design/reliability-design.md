# Reliability Design: u3-analytics-api

**Inputs:**
- `nfr-requirements/reliability-requirements.md` (NFR9.1 to NFR9.9);
- `nfr-requirements/performance-requirements.md` (NFR6.5, NFR6.6 and the Known limit);
- `functional-design/functional-spec.md` (WF5, States);
- `inception/contract-design/contract-summary.md` (the 503 meaning, U1's 10 s timeout);
- the answer in `nfr-design-questions.md` (Q1 = A).

## Error mapping

| Where it fails | Error | Answer | Requirement |
|----------------|-------|--------|-------------|
| `open_connection`: connect, greeting, login or `init_command` | any exception | 503 (`StorageUnavailable`) | NFR9.2 |
| Query step | `pymysql.MySQLError` with code 1205 (lock wait), 2006 (server gone) or 2013 (lost or timed out) | 503 | NFR9.2 |
| Query step | any other `pymysql.MySQLError`, such as 1146 (missing table) | 500 (`StorageError`) | NFR9.3 |
| Anywhere else | any other exception | 500, from the error-catching middleware | NFR9.3 |

These are the same rule and codes as Unit 2's `storage.py`. The 503 and 500 bodies use each endpoint's message (BR5.6, NFR9.4).

## Connection life cycle (NFR6.5, NFR9.7)

```python
def read_totals(settings) -> tuple[int, int]:
    try:
        conn = open_connection(settings)          # connect 5 s, read 3 s, write 3 s, init_command
    except Exception as e:
        raise StorageUnavailable(type(e).__name__, mysql_code(e)) from None
    try:
        with conn.cursor() as cur:
            cur.execute(TOTALS_SQL)
            return cur.fetchone()
    except pymysql.MySQLError as e:
        raise map_query_error(e) from None        # 503 for 1205/2006/2013, else 500
    finally:
        close_quietly(conn)                        # debug log of the class name only
```

- **No partial answers:** the route builds the answer only after the read has returned, so a failure never yields a partial answer (NFR9.5).
- **No connection at start:** nothing connects when the app starts (NFR9.1), and nothing is kept between requests. The first request after MySQL comes back therefore succeeds (NFR9.7).
- **No retries:** there is no retry and no circuit breaker. The next load from U1 is the retry (NFR9.8).
- **One consistent read:** each endpoint reads with one statement, so its numbers are consistent with each other (NFR9.9).
- **Empty table:** an empty table is a normal 200, with `[]`, or `null` and `0` (NFR9.6).

## Stub servers for the failure tests (NFR6.6, R-10)

`tests/stubs.py` holds small servers built on the standard library's `socket` module. Each one listens on `127.0.0.1` at a free port and runs in a daemon thread. The app is pointed at a stub with `use_settings(test_settings.with_host("127.0.0.1").with_port(stub.port))`. It records `reached`, the furthest step it got to, and the test asserts that step after the call.

| Stub | Behaviour | `reached` must be | Expected answer |
|------|-----------|-------------------|-----------------|
| none (closed port) | The test binds a free port on `127.0.0.1`, closes it, and points the app at it with `use_settings(test_settings.with_host("127.0.0.1").with_port(port))`. | (not applicable) | 503 on each of the three endpoints, with each endpoint's message. It takes about 2 s per call on Windows, where a refused connect still waits for the retries to finish, and close to 0 s on Linux and macOS. |
| `SilentServer` | Accepts the connection and sends nothing. | `accepted` | 503 in under 9 s (about 3 s) |
| `StallingServer` | Sends a MySQL 4.1 handshake that offers `mysql_native_password`, and answers OK to the login. Answers OK to every `COM_QUERY` that is not a `SELECT`, such as `init_command` and the autocommit setting. On the first `SELECT` it records it and then sends nothing. | `select_received` | 503 in under 9 s (about 3 s) |
| `DroppingServer` | Same as `StallingServer`, but it closes the socket on the first `SELECT`. | `select_received` | 503 (code 2013) |

## Test seams: pointing the app elsewhere without editing `.env` (R-05)

- **Copies of the settings:** `Settings` is a frozen dataclass. It has `with_host(host)`, `with_port(port)`, `with_password(password)` and `with_database(name)`, and each returns a changed copy made with `dataclasses.replace`. The `.env` file is never written.
- **How the app gets them:** the routes get `Settings` through the `get_settings` dependency, as in Unit 2. Tests build the app once and set `app.dependency_overrides[get_settings]` to the copy they need, through a fixture named `use_settings(settings)`. The fixture clears the override when the test ends.
- **The `_test` guard still applies:**
  - `conftest.py` builds `test_settings` only after the guard passes: the test database name must end in `_test` and must differ from the main name, ignoring case.
  - Every copy a test uses is made from `test_settings`.
  - `use_settings` checks the guard again on the copy's database name and refuses any copy that fails it, so no test can point the app at the main database.
  - The host, port and password overrides are not limited, because they only reach stubs, closed ports or the same test database.

## Connection closed exactly once (NFR6.8, R-04)

- **How it is counted:** a fixture wraps `pymysql.connections.Connection.close` at class level and counts the calls on each connection object. It also records every connection that is opened.
- **Each case:**

  | Case | How it is made | Expected |
  |------|----------------|----------|
  | Success | `GET /api/analytics/overall` against the test database | 200; one connection opened; `close` called exactly once on it |
  | Query error | the table is dropped, then `GET /api/analytics/overall`, and the table is recreated in a `finally` block | 500; one connection opened; `close` called exactly once |
  | Lost connection | `DroppingServer`, then `GET /api/analytics/overall` | 503; one connection opened; `close` called exactly once, and an error raised by `close` on the dead socket is swallowed and logged at DEBUG |

- **Connect failures:** when the connect step fails there is no connection object to close. The closed-port test checks that no connection was recorded.

## Real-database failure tests

- **Wrong password:** `use_settings(test_settings.with_password(<a generated wrong value>))`, then a 503 is expected.
- **Lock wait (1205), R-06:**
  - a second PyMySQL connection, using `test_settings`, runs `LOCK TABLES feedback WRITE`;
  - then the test calls `GET /api/analytics/overall`, timed with `time.perf_counter()`, and asserts all of these:
    - the status is 503;
    - the elapsed time is at least 1.5 s and under 3 s, which shows the 2 s lock wait really ran;
    - the error log line captured with `caplog` reads `code=1205`;
  - a `finally` block runs `UNLOCK TABLES` and closes the second connection;
  - all of this runs outside the statement capture.
- **Missing table:**
  - the test drops the table and expects 500 from each endpoint;
  - it recreates the table from `shared/schema.sql` in a `finally` block, so the table comes back even when an assertion fails (WF7 5).

## Health and recovery

- **No health endpoint:** C2 lists exactly three paths, so the health signal is an analytics call (observability-design.md).
- **Recovery test:** the app is pointed at the closed port through `use_settings` and answers 503. Then the override is switched back to `test_settings`, and the next call to the same app answers 200, with no restart.
- **No backup duty:** Unit 2 owns the data.
