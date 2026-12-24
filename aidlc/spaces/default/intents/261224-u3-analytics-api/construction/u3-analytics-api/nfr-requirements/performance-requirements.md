# Performance Requirements: u3-analytics-api

**Inputs:**
- `inception/requirements-analysis/requirements.md`: NFR6 (1 second with up to 10,000 rows) and A7;
- `inception/contract-design/contract-summary.md`: the 5-second connect limit and U1's 10-second timeout;
- `construction/u3-analytics-api/functional-design/functional-spec.md` (WF1 to WF5) and `rules.md` (BR2.4, BR5.4, BR6.3);
- the table definition in `shared/schema.sql`, which is read only and never edited here;
- the person's instructions for this unit: connect 5 s, read 3 s, write 3 s, server lock waits 2 s;
- answers in `nfr-requirements-questions.md`:
  - Q1 = A: an automated timing test;
  - Q2 = A: one connection per request, as in Unit 2. The person changed this from B at the approval gate, so there is no pool.

**Context:** this is a local, single-user tool on a developer machine. Load is a few calls each time the dashboard opens or its filter changes (FR4.6, A4). Each call opens one connection, answers from one query over at most 10,000 rows, and closes the connection.

## Requirements

| ID | Requirement | Verified by |
|----|-------------|-------------|
| NFR6.1 | With 10,000 rows in the table, each of these finishes in under 1 second on a developer machine: `GET /api/analytics/products`, `GET /api/analytics/overall`, and `GET /api/analytics/feedback` with each of `recent`, `high` and `low`. The time is measured around the `TestClient` call, after one warm-up call. It includes opening and closing the connection. | Automated test (Q1 = A). It loads 10,000 rows into the test table in one bulk insert, then times each call and fails at 1 second or more. |
| NFR6.2 | The 10,000 rows of NFR6.1 are spread over at least 50 products, every rating from 1 to 5, and a range of `created_at` values. So grouping, sorting and the tie-breaks do real work and are not a trivial case. | Review of the test's data builder |
| NFR6.3 | Each endpoint answers from one `SELECT` statement. It never runs one statement per row, and never reads more columns than its answer needs (BR4.1, BR5.1). What each statement returns: <ul><li>**products** (WF1): one row per stored feedback, with `id`, `product`, `product_key`, `rating` and `created_at`. The app groups them, counts, sums, picks the display name and sorts in Python. The case-folded name order (BR1.4) and the display-name rule (BR1.3) are not done in SQL.</li><li>**overall** (WF2): one row holding the whole-number `COUNT(*)` and `SUM(rating)`.</li><li>**feedback** (WF3): at most 10 rows of `id`, `product`, `rating`, `comment` and `created_at`, already in the filter's order (BR2.3).</li></ul> | Statement-capture test (NFR3.4) counts one data statement per request and checks the column lists |
| NFR6.4 | The feedback list asks the database for at most 10 rows with `LIMIT 10`. It never fetches the whole table and trims it in Python (BR2.4). | Statement-capture test checks for `LIMIT 10` |
| NFR6.5 | The MySQL host in `analytics-api/.env.example` is the literal `127.0.0.1`, not `localhost`, and the README explains why (see Known limit). Each request opens its own connection and closes it when the request ends, whether it succeeded or failed (Q2 = A, BR6.3, as in Unit 2). The connection has these limits: connect 5 s, read 3 s and write 3 s. The session also sets a server lock wait of 2 s (`lock_wait_timeout` and `innodb_lock_wait_timeout`). These are the same values as Unit 2. | Code review; test of the session settings |
| NFR6.6 | Each of these failures answers 503 within 9 seconds, so U1 shows its "could not load" text before its own 10-second timeout: <ul><li>**unreachable server:** nothing listens on the port, so the connection is refused or gets no answer;</li><li>**silent server:** it accepts the connection but never sends its greeting;</li><li>**stalled query:** the query is sent and no answer comes.</li></ul> | Three timed tests, one for each failure. Each uses a local stub server on 127.0.0.1 that the test controls, and asserts both that the status is 503 and that the time is under 9 seconds. Each stub records the furthest step it reached. The test fails if that step is not the one the case is meant to exercise, so a broken stub cannot pass by failing early: <ul><li>**unreachable:** no stub. The test picks a free port and closes it before the call, and nothing must be listening on it.</li><li>**silent server:** the stub must record that it accepted the connection, and that it sent nothing afterwards.</li><li>**stalled query:** the stub speaks enough of the MySQL protocol to send the greeting and accept the login and the session statements. It must record that it received the endpoint's `SELECT`, and then it sends nothing.</li></ul> |

## Known limit (the same as Unit 2)

The limits apply to each separate wait, not to the whole request. PyMySQL's 5-second connect limit covers only the network connect. After that, the greeting, the login and the two session statements each wait up to the 3-second read limit, and so does the query.

Two more points bound the "unreachable server" case:
- **Host name lookup has no time limit:** the 5-second limit starts only after the host name is turned into addresses, and that lookup is not limited.
- **The 5-second limit applies to each address:** PyMySQL connects through Python's `socket.create_connection`. That function tries each address the host name gives, in turn, and allows each one the full 5 seconds. For example, `localhost` can give both an IPv6 address (`::1`) and an IPv4 address (`127.0.0.1`). If MySQL listens only on IPv4, a refused or silent first address adds its own wait before the second one is tried.

So the 9-second promise in NFR6.6 holds for a host given as a single literal IP address. `analytics-api/.env.example` therefore uses `127.0.0.1`, not `localhost`, as the MySQL host. The README explains why: `127.0.0.1` needs no name lookup and gives exactly one address, so an unreachable database is reported within the 5-second connect limit. With `localhost` it can take twice as long.

Several stalls in one request are a separate limit. A server that stalls several times in one request, a little under each limit each time, could make that request take longer than 9 seconds. In that case U1 may time out first. Version 1 accepts this as a known limit, the same as Unit 2: it needs a server that is up but repeatedly slow at each step. The three single failures in NFR6.6 are tested and stay under 9 seconds. Re-check this against the pinned PyMySQL version (1.2.4) at Code Generation.

## Budgets and benchmarks

- **Typical call:** a few milliseconds to open the connection and log in, plus the query.
- **Index use:** `shared/schema.sql` indexes `product_key`, and has no index on `rating` or `created_at`. At 10,000 rows, sorting without an index fits well inside the 1-second budget. So this unit needs no schema change, which also fits "do not edit `shared/`".
- **Above 10,000 rows:** no target is set (A7). Version 1 accepts that the time grows with the table.

## Not required

- Caching of answers: every call reads the current data, so a saved feedback shows on the next load (FR4.6).
- Connection pooling: Q2 = A.
- Load or soak tests: the tool runs locally for one person (A5, A7).
