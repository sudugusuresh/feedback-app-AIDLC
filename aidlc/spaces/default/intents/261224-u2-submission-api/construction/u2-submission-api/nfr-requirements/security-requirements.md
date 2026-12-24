# Security Requirements: u2-submission-api

**Inputs:** `inception/requirements-analysis/requirements.md` (NFR1, NFR2, NFR3, FR6.4, A5); the project rules in `aidlc/spaces/default/memory/project.md` (Forbidden and Mandated); `construction/u2-submission-api/functional-design/rules.md` (BR1.1, BR4.4, BR5.3, BR5.5, BR6.2 to BR6.4) and `functional-spec.md`; `inception/contract-design/contract-summary.md` (CORS rules, C5 "no internal details"); answers in `nfr-requirements-questions.md`.

**Deployment shape:** a local, single-user developer tool. There is no login (requirements, Out of Scope), and nothing is hosted (team practices). The threats that still matter:
- secrets leaking into git;
- another website posting through the person's browser;
- SQL injection through free text;
- internal details or personal data in answers and logs;
- tests damaging the development database.

## Authentication and authorization

- No authentication or authorization. Every caller may submit (FR5.1, A5).
- The README states that the MySQL admin account is for local development only. A limited MySQL user is required before the app is hosted anywhere (unit-of-work.md U2).

## Requirements

| ID | Requirement | Verified by |
|----|-------------|-------------|
| NFR1.1 | MySQL host, port, user, password and database name (main and test) are read only from `submission-api/.env` or the environment. None appears in source code, committed configuration, tests or documentation. | Code review; `.env.example` holds placeholders only |
| NFR1.2 | `.gitignore` excludes every `.env` file before any connection detail is written (unit-of-work.md: the first change in U2). Only `.env.example` is committed. | `git check-ignore submission-api/.env` succeeds |
| NFR1.3 | A missing or empty required setting stops the app, the create-schema command or the test run with an error naming the setting, never its value (BR6.2). | Test that removes one setting |
| NFR1.4 | Logs never contain the database password or other connection secrets, and never the submitted email, product or comment (BR5.3). Database message text is never logged, only the error type and MySQL error code (NFR9.4). | Test that triggers a 500 and a 503 and checks the captured log |
| NFR1.6 | uvicorn listens on 127.0.0.1 only, port 8000, never `0.0.0.0`: the API has no login and connects with an admin account. The start command and the README both say `--host 127.0.0.1 --port 8000`. | README review; manual check of uvicorn's start line |
| NFR2.1 | CORS allows only the exact origins listed in settings (for example `http://localhost:3000`), never `*`. It allows the methods POST and OPTIONS and the header Content-Type, with no credentials (BR6.3). | Tests with a configured and an unconfigured Origin |
| NFR2.2 | Answers to a configured origin carry the CORS headers on errors too (422, 404, 405, 500, 503). Unexpected errors are turned into the standard 500 answer inside the CORS layer, so a 500 is never sent without CORS headers. | Tests with an allowed Origin on one 422 and on a real unexpected error (500) both find `Access-Control-Allow-Origin` |
| NFR2.3 | Only `Content-Type: application/json` is read (BR1.1), so another site cannot post feedback with a `text/plain` request that skips the browser's preflight. | Test: a `text/plain` body gets 422 and saves nothing |
| NFR3.1 | Every database statement passes values as bound parameters. No statement text is built from request data (BR4.4). | Code review; test that saves `x'); DROP TABLE feedback;--` and reads it back unchanged |
| NFR3.2 | No answer carries a stack trace, statement text, table or column name, host, user or exception text (C5, BR5.3). | Tests on 500 and 503 bodies |
| NFR3.3 | Text is stored exactly as sent after trimming. The API does not escape or strip markup; the UI shows it as plain text (NFR3, U1). | Test that stores `<script>` text unchanged |
| NFR4.4 | Tests never touch the development database. They run only when the test database name ends in `_test` and differs from the main one, checked before anything is dropped or created (BR6.4). | Tests of the guard itself |

**Data protection:** the email is personal data. It is stored only in the `feedback` table, never returned by this app, never logged, and never sent anywhere (FR3.4, FR6.4). No retention period is set (requirements A6).

**Out of scope here:** rate limiting, CAPTCHA and request size limits (requirements A5; Functional Design "Settled without a question").
