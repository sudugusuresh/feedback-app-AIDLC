# Performance Requirements: u2-submission-api

**Inputs:** `inception/requirements-analysis/requirements.md` (NFR6, requirements A7); `construction/u2-submission-api/functional-design/functional-spec.md` (W1) and `rules.md` (BR4.4, BR5.1); `inception/contract-design/contract-summary.md` (the 5-second connect limit, the UI's 10-second timeout); answers in `nfr-requirements-questions.md` (Q1 = A, Q2 = A, Q3 = A).

Scale is a developer machine: one person submitting at a time, up to 10,000 rows (NFR6, A7).

| ID | Requirement | Target | How it is checked |
|----|-------------|--------|-------------------|
| NFR6.1 | A valid submission completes quickly | The 201 answer arrives within 1 second when the table already holds 10,000 rows and the database is up | A pytest test seeds 10,000 rows in the test table, times one POST through `TestClient` and asserts under 1 second |
| NFR6.2 | A refused submission does not touch the database | A 404, 405 or 422 answer is produced without opening a database connection, and arrives within 100 ms | Tests run the 4xx cases with the database port setting pointing at a closed local port, still get 4xx (not 503), and assert each answer under 100 ms |
| NFR6.3 | Every answer arrives before the UI gives up | PyMySQL is opened with `connect_timeout=5`, `read_timeout=3`, `write_timeout=3` and `autocommit=True`, so saving is one `INSERT` statement with no separate commit. These timeouts apply to each socket call, not to a whole request. The 8-second limit (5 s to connect plus 3 s for the insert, below the UI's 10 seconds, D4) is promised for two cases: an unreachable server, and an insert that stalls. | Test 1: the port setting points at a closed local port; the POST answers 503 within 8 seconds. Test 2: a second connection holds `LOCK TABLES feedback WRITE` on the test table; the POST answers 503 within 8 seconds, then the lock is released. |

**Resource constraints:** one process (uvicorn, one worker, listening on 127.0.0.1 port 8000, see NFR1.6) and one database connection per request, closed when the request ends. No cache and no background work.
