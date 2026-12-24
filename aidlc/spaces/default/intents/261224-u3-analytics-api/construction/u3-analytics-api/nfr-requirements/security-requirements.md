# Security Requirements: u3-analytics-api

**Inputs:**
- `inception/requirements-analysis/requirements.md`: NFR1, NFR2, NFR3, NFR4, NFR9, FR3.4, FR6.4, A5 and A6;
- the project rules in `aidlc/spaces/default/memory/project.md` (Forbidden and Mandated);
- `construction/u3-analytics-api/functional-design/rules.md` (BR4.1, BR4.2, BR5.1 to BR5.6, BR6.1, BR6.2, BR6.4) and `functional-spec.md` (WF6 settings table, WF7);
- `inception/contract-design/contract-summary.md` (CORS rules; C5 says answers carry no internal details);
- the person's instructions for this unit (only `SELECT`; email never selected; 127.0.0.1:8001; the CORS start checks; log only the error type and code; no `${...}` expansion; the `_test` guard; no real database names in documents; no code imported from `submission-api`; `shared/` not edited);
- answers in `nfr-requirements-questions.md`: Q4 = A (access log kept).

**Deployment shape:** a local, single-user developer tool that only reads. It has no login (requirements, Out of Scope) and is not hosted anywhere (team practices). The threats that still matter:
- secrets leaking into git;
- another website reading the analytics through the person's browser;
- the email, which is personal data, leaking through an answer or a log;
- SQL injection through the `filter` value;
- this app changing data it should only read;
- internal details in answers and logs;
- tests damaging the development database or Unit 2's test database.

## Authentication and authorization

- There is no authentication or authorization. Every caller may read the analytics (FR5.1, A5). The data shown is ratings and comments, never emails (FR3.4).
- **Database account:** the app connects with the same MySQL admin account as Unit 2. The person set this at Delivery Planning, and it replaced an earlier read-only user (see unit-of-work.md, U3, "Implementation notes and constraints", "MySQL account").
  - The database itself would let this account write. Only the code keeps the app read-only: it has no write endpoint, it runs only `SELECT` statements (NFR3.4), and its tests check that write methods answer 405 (BR5.2).
  - So in version 1 nothing on the database side stops the "this app changing data" threat.
  - The README says the admin account is for local development only. Before the app is hosted anywhere, it needs a MySQL user that holds only `SELECT` on the `feedback` table. The app works with such a user unchanged, because it only reads (BR5.1).

## Requirements

| ID | Requirement | Verified by |
|----|-------------|-------------|
| NFR1.1 | The MySQL host, port, user, password, main database name and test database name are read only from `analytics-api/.env` or the environment. None of them appears in source code, committed configuration, tests or documentation. Documents name the settings, never their values, and never a real database name (person's instruction). | Code review; `analytics-api/.env.example` holds placeholders only. Its one concrete value is the host `127.0.0.1`, the standard local loopback address that every machine has and not anyone's real detail. The person asked for it at the NFR Requirements gate (R-11). |
| NFR1.2 | `analytics-api/.env` is excluded by `.gitignore` before any connection detail is written. Only `analytics-api/.env.example` is committed. | `git check-ignore analytics-api/.env` succeeds |
| NFR1.3 | Values in `.env` are taken literally, with no `${...}` expansion (person's instruction, BR6.1). A missing or invalid required setting stops the app with an error that names the setting, never its value (WF6 settings table). | Tests: one setting removed, one invalid, and a value holding `${X}` read back unchanged |
| NFR1.4 | Logs never contain the database password or other connection details. They never contain an email, product name or comment either. For a database failure, only the error type and the MySQL error code are logged, never the message text (person's instruction, BR5.6). | Test that triggers a 500 and a 503 and checks the captured log |
| NFR1.5 | The server's per-request access log stays on (Q4 = A). It holds the client address, method, path, query and status, and no body. Every request here is a `GET` with at most a `filter` value, so the access log holds no personal data. | Review of a sample access line in the README |
| NFR1.6 | uvicorn listens only on 127.0.0.1, port 8001, never `0.0.0.0`. The documented start command and the README both say `--host 127.0.0.1 --port 8001` (person's instruction). The address is chosen on the command line, outside the app, so only the documented start command enforces it. | README review; manual check of uvicorn's start line |
| NFR1.7 | The app imports no code from `submission-api/`, and nothing under `shared/` is changed by this unit. `shared/schema.sql` is only read, by the tests (person's instruction). | Code review; `git diff main -- shared/` is empty in the pull request |
| NFR2.1 | CORS allows only the exact origins listed in `CORS_ORIGINS`, never `*`. The app refuses to start when: <ul><li>the list is empty;</li><li>the list contains `*`;</li><li>an entry is not a plain origin. A plain origin is `http` or `https`, then `://`, a host, and an optional port, with no path (not even a trailing `/`), no query, no fragment and no user part (BR6.2, WF6 settings table).</li></ul> Entries are separated by commas, and spaces around an entry are ignored. CORS allows the methods GET and OPTIONS, and no credentials. Unit 2 has no format check to copy, so this check belongs to this unit. | Start tests: an empty list; `*`; `http://localhost:3000/` (trailing slash); `http://localhost:3000/app` (path); `localhost:3000` (no scheme); `ftp://localhost` (wrong scheme). Each must refuse to start with a message naming `CORS_ORIGINS`. Start tests that must start: `http://localhost:3000`, and two origins separated by a comma. Request tests: one configured `Origin` and one unconfigured `Origin`. |
| NFR2.2 | Answers to a configured origin carry the CORS headers on errors too: 400, 404, 405, 500 and 503. Unexpected errors are turned into the standard 500 answer inside the CORS layer, so a 500 is never sent without CORS headers (as in Unit 2). | Tests with an allowed `Origin` find `Access-Control-Allow-Origin` on: <ul><li>a 400 (bad filter);</li><li>a 404 (unknown path);</li><li>a 405 (`POST` on an analytics path);</li><li>a real unexpected error (500);</li><li>a 503.</li></ul> |
| NFR2.3 | A request from an origin that is not configured gets no `Access-Control-Allow-Origin` header (NFR2). | Test with an unconfigured `Origin` |
| NFR3.1 | Every database statement is fixed text in the code. The `filter` value never becomes part of a statement: it is matched against `recent`, `high` and `low`, and anything else is answered 400 before the database is touched (BR2.2). | Test: `filter=recent;DROP TABLE feedback` gets 400, and the table is unchanged |
| NFR3.2 | No answer carries a stack trace, statement text, table or column name, host, user or exception text (C5, BR5.6). | Tests on the 500 and 503 bodies |
| NFR3.3 | Stored text is returned exactly as stored. The API does not escape or strip markup; the UI shows it as plain text (BR4.2, NFR3, U1). | Read-back tests of AC1.1.5 and AC1.3.5, plus `<script>` text returned unchanged |
| NFR3.4 | The app only reads. Every statement it sends is a `SELECT`, apart from exactly one allowed statement, the session time-limit setting from `init_command`: `SET SESSION lock_wait_timeout = 2, innodb_lock_wait_timeout = 2` (NFR6.5). It never writes data, never changes a table, never names the `email` column and never uses `SELECT *` (BR4.1, BR5.1, person's instruction). Statements are captured at PyMySQL's `Connection.query`. Every statement passes through that point, including those sent by `Cursor.execute`, `callproc` and `init_command`. The driver's own protocol commands (the login, the character-set and autocommit commands, and the close) do not pass through it, and the proof does not cover them. | Statement-capture test over every endpoint test (WF7 6.2), installed at `Connection.query`. Test setup is not part of the capture |
| NFR3.5 | No answer has an `email` field, and every success answer has exactly the contract's fields (closed shapes, C2, BR4.1). | Shape tests on all three endpoints |
| NFR3.6 | `/docs`, `/redoc` and `/openapi.json` are turned off and answer 404, as in Unit 2 (BR5.3). | Tests |
| NFR4.4 | Tests never touch the development database. They run only when the test database name ends in `_test` and differs from the main name, ignoring case. This is checked before anything is dropped or created (BR6.4). The guard does not detect Unit 2's test database, because this unit never reads Unit 2's settings (WF6). Keeping the two test databases apart rests on the README, which says each unit needs its own test database, and on the person's own settings. | Tests of the guard itself, including a case-only match; README review |

**Data protection:** the email is personal data. This unit never reads it, never returns it and never logs it (FR3.4, FR6.4, BR4.1). It stays only in the `feedback` table that Unit 2 owns. No retention period is set (requirements A6).

**Accepted risk for version 1 (the person's decision at the approval gate):** CORS stops another website from reading an answer from a different origin. It does not stop DNS rebinding, where a web page points its own hostname at 127.0.0.1 and the browser then treats the call as coming from the same origin. The answers hold ratings, product names and comments, never emails. No Host header check is added in version 1. Revisit this before the app is hosted anywhere.

**Out of scope here:**
- rate limiting (requirements A5);
- TLS between the app and MySQL, since both run on the same machine;
- a read-only database account, which is a README note for hosting later, not a version 1 requirement.
