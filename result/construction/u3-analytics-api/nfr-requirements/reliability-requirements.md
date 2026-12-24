# Reliability Requirements: u3-analytics-api

**Inputs:**
- `inception/requirements-analysis/requirements.md`: NFR6, NFR8, NFR9, FR3.6 and AC2.4.2;
- `inception/contract-design/contract-summary.md`: the 503 meaning, the 5-second connect limit and U1's 10-second timeout;
- `construction/u3-analytics-api/functional-design/rules.md` (BR2.5, BR5.4 to BR5.6, BR6.3) and `functional-spec.md` (WF5, WF6, States);
- the person's instructions for this unit (503 when a connection cannot be opened, is lost or times out; 500 for any other error; both in the standard shape with CORS headers);
- answers in `nfr-requirements-questions.md`: Q2 = A, one connection per request as in Unit 2 (changed from B at the approval gate).

**Availability target:** none is set for version 1. The app runs on demand on one machine (team practices). The aim is that it never answers wrongly: when it cannot give the data, it says so plainly.

## Requirements

| ID | Requirement | Verified by |
|----|-------------|-------------|
| NFR9.1 | The app starts without the database. It does not connect at start, so the dashboard can open and show "could not load" when MySQL is down (BR6.3, WF6). | Test: start with the database port closed; the first call answers 503 |
| NFR9.2 | It answers 503 when a connection cannot be opened, is lost during the request, or times out. That includes a lock wait that runs out (MySQL codes 2003, 2006, 2013 and 1205) and a failed login (person's instruction, BR5.4). | Tests: <ul><li>a closed port;</li><li>a wrong password, against the real test database;</li><li>a server that never sends its greeting, a stalled query, and a dropped connection, each through a stub server the test controls (NFR6.6);</li><li>a lock wait (1205), against the real test database. A second connection in the test runs `LOCK TABLES feedback WRITE` and holds the lock. Each endpoint is then called and must answer 503 within about the 2-second lock wait plus 1 second. Afterwards the second connection runs `UNLOCK TABLES` and is closed, even if the test fails. That second connection is test setup and is not part of the read-only proof (NFR3.4).</li></ul> |
| NFR9.3 | It answers 500 for any other error, including a missing table (BR5.5). | Test that drops the table, then recreates it (WF7 5) |
| NFR9.4 | 503 and 500 answers use the standard shape `{message, errors: []}` with each endpoint's message, and carry the CORS headers for an allowed origin (BR5.6, NFR2.2). | Tests on each endpoint |
| NFR9.5 | A partial answer is never sent. A failure at any step turns the whole answer into the error (WF5 7). | Test: a failure after the query starts gives 503 or 500, never a 200 |
| NFR9.6 | No data is a success, never an error: an empty table gives `200` with `products: []`, `average_rating: null` with `total_count: 0`, and `items: []` (BR2.5). | Empty-table tests |
| NFR9.7 | The app recovers by itself with no restart. After the database comes back, the next request succeeds, because every request opens a fresh connection and closes it at the end (BR6.3, NFR6.5). A broken connection is never kept or reused. | Test: a call while the database is down gives 503, and the next call after it is back gives 200, with no restart |
| NFR9.8 | There is no automatic retry inside a request. The caller (U1) tries again on its next load (WF5 6). | Code review |
| NFR9.9 | Reads are consistent: each answer comes from one `SELECT`, so its counts and averages agree with each other (NFR6.3). | Statement-capture test |

## Fault tolerance and degradation

- **Database down:** each section of the dashboard shows its own "could not load" text (C2 UI table). The other sections still load once the database is back.
- **Server restart:** nothing is lost, because the app holds no data (NFR6.9).
- **Backup and recovery:** the data lives in MySQL, which Unit 2 owns, so this unit has no backup duty.
