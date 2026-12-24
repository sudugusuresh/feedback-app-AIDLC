# Bolt Plan: Product Feedback Application

A **Bolt** is one build pass over a piece of the work, ending in something that runs and is tested.

**Sources:**
- `requirements.md` and `components.md`;
- `unit-of-work.md` and `unit-of-work-dependency.md`;
- `unit-of-work-story-map.md`;
- `contract-summary.md`;
- the team practices;
- the answers in `delivery-planning-questions.md`: Q1 = A, Q2 = B, Q3 = the README SQL script, and the follow-up = B.

## Plan summary

| # | Bolt | Unit | Branch and merge | Walking skeleton |
|---|------|------|------------------|------------------|
| 1 | b1-submission-api | U2 u2-submission-api | its own branch from `main`, squash-merged as one commit named `b1-submission-api` | no |
| 2 | b2-analytics-api | U3 u3-analytics-api | same, `b2-analytics-api` | no |
| 3 | b3-frontend-ui | U1 u1-frontend-ui | same, `b3-frontend-ui` | no |

- **One unit per Bolt (Q1 = A).** Each Bolt ends in a pull request merged into `main`, with its tests, formatter and linter passing locally. There is no CI.
- **One Bolt at a time,** in this order. The order is the person's build order and the only one the dependencies allow.
- **No walking skeleton** (a thin first slice through every part). The team practices are skeleton-off.
- **MySQL first (Q2 = B):** inside each API Bolt, the MySQL setup is proven before any endpoint is built.

## Bolt 1: b1-submission-api (U2)

**Included unit:** U2 u2-submission-api, which builds FeedbackSubmission, `shared/schema.sql`, `shared/examples/`, the root README skeleton and `.gitignore`.

**Stories:**
- US1.1 to US1.4;
- the U2 part of US2.4 (404, and 405 for GET);
- its part of US4.1.

**Order inside the Bolt (MySQL first, Q2 = B):**
1. **`.gitignore` first.** Before any connection detail is written anywhere, the first change in this Bolt adds `.env` (every folder) to `.gitignore`. Only `.env.example` files with placeholder values are committed.
2. **Connection details.** Before code generation, the person is asked for the MySQL connection details; they gave the server and admin account in chat. These are written only to the uncommitted `submission-api/.env`, and the person adds the password there themselves. Both APIs and the tests use this one admin account.
3. **`_test` guard.** The tests connect as the admin account, so the test setup runs only when the test database name ends in `_test`. When it does not, or when the main and test settings name the same database, the setup stops with an error before touching any table.
4. **README SQL script.** The person runs it once. It creates the development database and the two test databases, whose names end in `_test`.
5. **Schema and timeout:**
   - `shared/schema.sql` and the create-schema command, safe to run twice;
   - the 5-second connect timeout and 503 when MySQL is unreachable.
6. The shared example files (C4) and the checks.
7. `POST /api/feedback` (C1) and the error shape (C5).
8. CORS, error-answer CORS headers, and README sections. The README states that the admin account is for local development only, and that a limited MySQL user is required before the app is hosted anywhere.
9. `scripts/verify.sh`, the verification command the person approved. For each unit folder that exists, it runs the formatter check, the linter and the tests with coverage, and stops on the first failure. Bolts 2 and 3 are picked up automatically once their folders exist.
   - **On Windows:** the script runs in Git Bash, which comes with Git for Windows and is installed on this machine (`C:\Program Files\Git\bin\bash.exe`). In PowerShell or cmd, `bash` is not on the PATH, so the README tells the person either to run the command from a Git Bash window or to use `& "C:\Program Files\Git\bin\bash.exe" scripts/verify.sh`. The README lists everything the script needs:
     - Git for Windows (Git Bash);
     - Python 3.12 with each API's virtual environment created;
     - Node.js and npm with `npm install` run in `frontend/`;
     - a running MySQL server;
     - filled-in `.env` files.

**Definition of Done:**
- pytest passes against the U2 test database, covering:
  - valid saves;
  - missing, blank and invalid fields, including every shared example;
  - one row per success and none on failure;
  - 503 with MySQL down, and 404 and 405 in the standard shape;
  - CORS headers on an error answer;
  - the same-database guard and the `_test` name guard.
- Coverage is reported, with no floor.
- Black, Ruff and the README steps work on a clean checkout.
- No connection detail is in any committed file.
- The pull request is merged into `main`.

**Confidence hypothesis:** the person's MySQL server, reached only through `.env`, stores feedback exactly as typed (quotes, SQL-looking text, 1000 emoji). The shared examples run in Python. Tests never touch the development database.

**Expected demo:**
1. Run the create-schema command twice; the second run changes nothing.
2. Start the API on port 8000.
3. POST one valid feedback, which answers 201 "Feedback submitted", and one invalid feedback, which answers 422 with field messages.
4. Stop MySQL and POST again, which answers 503.

## Bolt 2: b2-analytics-api (U3)

**Included unit:** U3 u3-analytics-api, which builds FeedbackAnalytics.

**Stories:**
- US2.1 to US2.4;
- the read-back parts of US1.1 and US1.3 (AC1.1.5, AC1.3.5);
- its part of US4.1.

**Order inside the Bolt (MySQL first):**
1. `analytics-api/.env` with the same admin account and its own test database.
2. The test setup that loads `shared/schema.sql`, the same-database and `_test` name guards, and the 5-second connect timeout with 503.
3. Product ratings, then the overall rating, then the filtered list (C2).
4. 400, 404, 405 and the error texts. CORS. README sections.

**Definition of Done:**
- pytest passes against the U3 test database, covering:
  - grouping, ordering and tie-breaks;
  - text averages rounded half up;
  - empty-data answers;
  - an unknown filter;
  - no email in any answer;
  - 405 on every write method;
  - 503 with MySQL down;
  - stored text read back unchanged.
- U3 imports no U2 code.
- Coverage is reported. Black, Ruff and the README steps work.
- The pull request is merged.

**Confidence hypothesis:** an app that reads only the shared table and its definition file, with no U2 code, gives the exact numbers and orders the dashboard needs. It stays read-only through its code alone, although it uses the admin account.

**Expected demo:** with the rows from Bolt 1, call the three GET endpoints on port 8001 and compare the answers with the M6 sample numbers. Call the list endpoint with `filter=High`, which answers 400, and POST to an analytics path, which answers 405.

## Bolt 3: b3-frontend-ui (U1)

**Included unit:** U1 u1-frontend-ui, which builds FeedbackRules, ApiClient, FeedbackForm, AnalyticsDashboard and AppShell.

**Stories:**
- US3.1 to US3.7;
- US4.1, including the end-to-end README steps.

**Order inside the Bolt:**
1. FeedbackRules and its Vitest suite reading `shared/examples/`.
2. ApiClient, with two base URLs, the 10-second timeout and the five results (C5).
3. FeedbackForm.
4. AnalyticsDashboard.
5. AppShell, routes, titles and Page not found.
6. README and the end-to-end steps.

**Definition of Done:**
- Vitest and React Testing Library pass with the APIs mocked, covering every banner, the busy state, focus, the section states, the filter, "Show more", and no email shown.
- Every shared example gives the same result as in Bolt 1.
- Prettier and ESLint pass, and coverage is reported.
- The manual end-to-end check in US4.1 passes with all three apps running. This is the only guard against mock drift (contract known limit).
- The pull request is merged.

**Confidence hypothesis:** the contracts pinned in Contract Design are enough to build the UI against mocks, and it then works first time against the real APIs.

**Expected demo:**
1. Open `http://localhost:3000`, which redirects to `/feedback`.
2. Submit one feedback.
3. Open `/analytics` and see it counted.
4. Stop the submission API and see the "could not submit" banner.
