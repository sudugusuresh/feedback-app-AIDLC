# Units of Work: Product Feedback Application

**Inputs:**
- `components.md` and `decisions.md` (Domain Design, ADR-001 to ADR-008);
- `requirements.md`;
- `stories.md`;
- the refined mockups (`mockups.md`, `interaction-spec.md`);
- the answers in `units-generation-questions.md`: Q1 = B, Q2 = A, Q3 = A, Q4 = B, and the plan approved.

**Fixed inputs:**
- Exactly three units, as the request names them.
- Two separate FastAPI apps (ADR-003).
- Unit 2 owns `shared/` (ADR-002, ADR-005, ADR-006).
- Local run only, with no Docker.

## Units

| Unit ID | Directory | Name | Kind | Deployment model | Complexity | Repository folder |
|---------|-----------|------|------|------------------|------------|-------------------|
| U1 | u1-frontend-ui | Frontend UI (React, JavaScript) | ui | standalone: Vite dev server on port 3000 | L | `frontend/` |
| U2 | u2-submission-api | Feedback Submission API (FastAPI) | service | standalone: its own uvicorn process on port 8000 | M | `submission-api/` and `shared/` |
| U3 | u3-analytics-api | Feedback Analytics API (FastAPI) | service | standalone: its own uvicorn process on port 8001 | M | `analytics-api/` |

All three live in the one repository. Each unit is built on its own short-lived branch and squash-merged into `main` through a pull request (team practices).

## U2: Feedback Submission API (`u2-submission-api`)

**Description:** a FastAPI app that checks one feedback and saves it to the shared MySQL `feedback` table.

**Components built:** FeedbackSubmission (owns the Feedback entity).

**Responsibilities:**
- The POST endpoint that accepts one feedback, applies every rejection rule in FR2.2, FR6.2, FR6.3 and FR6.4, trims values (FR2.4), builds `product_key` (FR6.1, ADR-007), sets `created_at` in UTC, and writes one row with a parameterized statement. It answers "Feedback submitted".
- Error answers in the standard error shape (NFR9), including 404, 405 and 5xx when MySQL cannot be reached (FR2.6, AC2.4.3).
- `shared/schema.sql`: the only table definition, with the columns, types and collation set in ADR-008.
- The create-schema command, `python -m feedback_submission.create_schema`, which runs `shared/schema.sql` and is safe to run again (ADR-006).
- The shared example files `shared/examples/email-in-text.json`, `length.json`, `trimming.json` and `email-format.json`, in the format of ADR-005.
- Its settings from its own uncommitted `submission-api/.env`, with a committed `.env.example`; CORS allows the React origin (`http://localhost:3000`) from configuration.
- pytest with `TestClient` against a separate MySQL test database, reading `shared/schema.sql` and `shared/examples/`. Coverage is reported with pytest-cov, and no floor applies.
- Its sections of the root README: create the database and table, run the app, run its tests.

**Boundaries:**
- It never reads analytics.
- It imports nothing from U3 or U1.

**Implementation notes and constraints:**
- Its own `submission-api/pyproject.toml` (Black, Ruff) and virtual environment; the Python package is `feedback_submission`.
- MySQL connection details are asked of the person when this unit's Code Generation first needs them. They are written only to the uncommitted `.env` and never hardcoded (project rules). `.env` is added to `.gitignore`.
- The root README documents the shared-file test rule (ADR-005), along with the MySQL 8.0.16 note for the rating CHECK (ADR-008).
- Test database (set by the person):
  - `submission-api/.env` also carries separate test-database settings. Tests always use that database, never the main one.
  - The test setup stops with an error, before touching any database, if the main and test settings name the same database.
  - Tests use the same MySQL admin account as the app (set by the person at Delivery Planning), so they can create the table and insert and delete rows in the test database.
  - Tests run only when the test database name ends in `_test`. Otherwise the setup stops with an error before touching any table.
- README: states that the admin account is for local development only, and that a limited MySQL user is required before the app is hosted anywhere. It also lists what `scripts/verify.sh` needs on Windows (Git Bash).

## U3: Feedback Analytics API (`u3-analytics-api`)

**Description:** a read-only FastAPI app that answers the dashboard's three questions, with no email in any answer.

**Components built:** FeedbackAnalytics, with the ProductRating and FeedbackListItem read models and the overall rating value.

**Responsibilities:**
- GET endpoints for:
  - product-wise ratings (FR3.1);
  - the overall rating and total count (FR3.2);
  - up to 10 feedbacks filtered by recent, high or low (FR3.3, FR3.6, D3).
- Valid empty answers with no data (FR3.5). Exact decimal averages rounded half up to one decimal (D1). `created_at` in ISO 8601 with Z (NFR8).
- No email in any answer (FR3.4); list items hold only id, product, rating, comment and created_at.
- Errors in the standard error shape: 405 for write methods, 404, and 5xx when MySQL cannot be reached (AC2.4.2, AC2.4.3).
- Its settings from its own uncommitted `analytics-api/.env`, with a committed `.env.example`. CORS allows the React origin from configuration.
- pytest with `TestClient` against a separate MySQL test database whose table is created by loading `shared/schema.sql`. This includes the read-back checks for AC1.1.5 and AC1.3.5, which prove that stored text comes back unchanged. Coverage is reported with pytest-cov, and no floor applies.
- Its sections of the root README.

**Boundaries:**
- It never writes rows and never changes the schema.
- It imports no U2 code (ADR-002). Its only link to U2 is the table and the file `shared/schema.sql`.

**Implementation notes and constraints:**
- Its own `analytics-api/pyproject.toml` (Black, Ruff) and virtual environment; the Python package is `feedback_analytics`.
- Its queries are read-only and parameterized (NFR3), and group by the stored `product_key` (ADR-007).
- MySQL details: they are asked of the person when this unit's Code Generation first needs them. They are written only to the uncommitted `analytics-api/.env` and are never hardcoded or copied from U2 (project rules).
- MySQL account (set by the person at Delivery Planning, replacing the earlier read-only user): the app connects with the same MySQL admin account as U2. It stays read-only by its code: there is no write endpoint, it runs only SELECT statements, and its tests check that write methods answer 405.
- Test database (set by the person):
  - `analytics-api/.env` also carries separate test-database settings. Tests always use that database, never the main one.
  - Tests run only when the test database name ends in `_test`. Otherwise the setup stops with an error before touching any table.
  - The test setup stops with an error, before touching any database, if the main and test settings name the same database.

## U1: Frontend UI (`u1-frontend-ui`)

**Description:** the React (JavaScript) app with the feedback page, the analytics page, and the shared header.

**Components built:** FeedbackRules, ApiClient, FeedbackForm, AnalyticsDashboard and AppShell.

**Responsibilities, by screen and control in the refined mockups:**
- **Feedback page (M1 to M5):**
  - the product, email and comment fields, and the 1 to 5 rating radios;
  - the live character counts (RM2a), the field messages and the busy state;
  - the success, could-not-submit, timeout and not-confirmed banners, each with Try again where the mockups show it, and the focus rules.
- **Analytics page (M6 to M8):**
  - the overall rating card and the product table;
  - the Recent, High and Low filter and the feedback list with "Show more" past 200 characters;
  - each section's loading, empty and error states, with Try again.
- **Shell (M9 and RM8a):**
  - the header with "Give feedback" and "Analytics", and the skip link;
  - the routes `/feedback` and `/analytics`, with `/` redirecting to `/feedback`;
  - the "Page not found" screen;
  - the tab title and headings of each page, as in the interaction spec section "Page titles and headings" (for example "Give feedback - Product Feedback").
- **FeedbackRules:** the browser-side checks, with a Vitest suite that reads `shared/examples/`.
- **ApiClient:**
  - two base URL settings, one for each API, from `frontend/.env` (Vite `VITE_` variables), with a committed `.env.example`;
  - the 10-second timeout;
  - the five distinct submission results;
  - no database access (project rule).
- **Styling:** plain CSS variables from the design-system mapping.
- **Tests:** Vitest with React Testing Library, with the backend calls mocked. Coverage is reported with Vitest coverage, and no floor applies.
- **README:** its sections of the root README, plus the end-to-end steps for US4.1 (AC4.1.1 to AC4.1.3), which need all three units running.

**Boundaries:**
- It talks only to the two APIs over HTTP.
- It imports no Python code. It reads only `shared/examples/` in its tests.

**Implementation notes and constraints:**
- Vite dev server on port 3000.
- Prettier and ESLint with the React and React Hooks plugins at `frontend/`.
- React Router for the routes. Designed for screens 1024 px and wider, stacking below that width.

## Cross-unit notes

- **Root files owned with U2:**
  - the root `README.md` skeleton;
  - `.gitignore`, covering every `.env`. It is the first change in U2, made before any connection detail is written; only `.env.example` files with placeholders are committed.

  U3 and U1 each add their own README sections in their pull requests.
- **Shared-file test rule (ADR-005), written in the README:**
  - a change to `shared/examples/` runs the U2 and U1 tests;
  - a change to `shared/schema.sql` runs the U2 and U3 tests.
- **Error shape and API paths:** the error shape that both APIs use, and the exact paths, request and response shapes, are pinned in Contract Design.
