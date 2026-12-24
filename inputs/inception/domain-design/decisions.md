# Architecture Decision Records: Domain Design

**Inputs:** `requirements.md`, `stories.md`, `team-practices.md`, `components.md` (this stage), the answers in `domain-design-questions.md` (Q1 to Q5), and the person's decisions at the Domain Design gate (review R-01 to R-08).
**Status of every ADR below:** Accepted when this stage is approved. **Date:** 2026-12-24.

| ADR | Title |
|-----|-------|
| ADR-001 | Split the backend into a writer and a reader over one shared table |
| ADR-002 | The analytics app reads the table with its own queries and the shared table definition |
| ADR-003 | Two separate FastAPI apps, each with its own settings, error handling and CORS |
| ADR-004 | The React app is split into rules, client, pages and shell |
| ADR-005 | Shared example files for the duplicated checks, owned by Unit 2 |
| ADR-006 | The table is created by a separate, repeatable command that runs shared/schema.sql |
| ADR-007 | The product key is computed once, when feedback is saved |
| ADR-008 | The feedback table's columns, types and collation |

## ADR-001: Split the backend into a writer and a reader over one shared table

**Context**

- **The request:** it asks for a submission API and an analytics API over "one shared feedback table".
- **Two sets of rules:**
  - Submission rules: validation, normalization and saving (FR2, FR6).
  - Analytics rules: grouping, rounding, ordering and filters (FR3).
  - They change for different reasons, and the request makes them separate units, built in the order Unit 2 then Unit 3.
- **Limits:** only the submission side may write (FR3.7), and email must never leave the analytics side (FR3.4).

**Decision**

- **Writer:** FeedbackSubmission is the only writer. It owns the Feedback entity, the table definition and the create-schema command.
- **Reader:** FeedbackAnalytics only reads. It owns two derived read models, ProductRating and FeedbackListItem, plus the overall rating value. None of them are stored.

**Consequences**

- **Positive:**
  - Each side is built and tested in the requested order.
  - The read side cannot write, by design.
  - Keeping email out of answers has one owner.
- **Negative:** the two sides are coupled through the table. ADR-002 and ADR-008 keep that coupling to one file.

**Alternatives Rejected**

- **One FeedbackService for both:** it mixes write and read rules, hides the unit split the request asks for, and turns the read-only guarantee into a convention.
- **The analytics side keeps its own copy of the data:** it needs a sync mechanism, which goes against "one shared feedback table".

## ADR-002: The analytics app reads the table with its own queries and the shared table definition

**Context**

- **Your answers:** Q1 = A, analytics writes its own read queries and imports no submission code. At the gate (R-01) the reviewer found a gap: the analytics tests had no way to create the table without running submission code.

**Decision**

- **One table definition:** `shared/schema.sql`, owned by Unit 2 (FeedbackSubmission), is the only definition of the feedback table (R-01).
- **Unit 2 uses it:** its create-schema command and its pytest suite load this file.
- **Unit 3 uses it too:** the FeedbackAnalytics pytest suite loads the same file directly to create its test table. Unit 3 imports no Unit 2 code.
- **Own queries:** FeedbackAnalytics writes its own read-only, parameterized SQL against the columns in that file.

**Consequences**

- **Positive:**
  - Unit 3 builds and tests without Unit 2's code.
  - Both suites run against the same table definition, so a column change shows up in Unit 3's tests at once.
- **Negative:** Unit 3 depends on a file that Unit 2 owns. A change to `shared/schema.sql` must be checked against the analytics queries in the same pull request.
- **Security:** both apps use parameterized statements (NFR3). At Delivery Planning, the person decided that both apps and their tests connect with the same MySQL admin account. This replaces the read-only analytics user set at Units Generation. The analytics app is therefore read-only by its code, not by the database:
- it has no write endpoint and runs only SELECT statements;
- its tests check that every write method answers 405.

It still reads its credentials from its own uncommitted `.env` (ADR-003).

**Alternatives Rejected**

- **A shared data-access module that analytics imports (Q1 = B):** Unit 3 could not be built without Unit 2's code.
- **Run Unit 2's create-schema command from Unit 3's tests:** that is Unit 2 code, the same dependency as above.
- **Unit 3 keeps its own copy of the table definition:** nothing would catch a mismatch between the copies.

## ADR-003: Two separate FastAPI apps, each with its own settings, error handling and CORS

**Context**

- **Your answer:** Q2 = B, each API keeps its own settings, error shape and CORS.
- **The reviewer's point (R-02):** that only works when the two APIs are separate apps. In one FastAPI app, settings, error handlers and CORS are app-level and would be shared.
- **Your decision at the gate:** two separate FastAPI apps.

**Decision**

- **Two apps:** FeedbackSubmission (Unit 2) and FeedbackAnalytics (Unit 3) are two separate FastAPI apps, each started by its own uvicorn process on its own port.
- **Each app owns:**
  - its settings, read from `.env` and never hardcoded (NFR1);
  - its database connection;
  - its error handlers, which produce the standard error shape (NFR9), including for 404 and 405;
  - its CORS setup from configured origins (NFR2).
- **The React app:** ApiClient has one base URL setting for each API.
- **Units Generation:** this decision is carried into it as a fixed constraint, not reopened there.
- **Open question closed:** this ADR closes requirements open question OQ1 (one app or two). It replaces the earlier team-practices wording that left this to Units Generation; at the person's request, the team practices now say two separate FastAPI apps.

**Consequences**

- **Positive:**
  - Each app can be run, tested and changed alone.
  - The analytics app can use separate, read-only database credentials (ADR-002).
- **Negative:**
  - Two processes to start, which the README documents (NFR5), and two base URLs in the UI.
  - The error shape is written twice and could drift. Contract Design pins one shape, and both app test suites check it, including 404 and 405.
- **Neutral:** Units Generation decides whether the two apps share one `.env` or have one each, and the port numbers.

**Alternatives Rejected**

- **One FastAPI app with two routers:** one process, but settings, errors and CORS would be shared, which goes against Q2.
- **A shared backend package used by two apps (Q2 = A):** less duplication, but neither app would be self-contained.

## ADR-004: The React app is split into rules, client, pages and shell

**Context**

- **What the UI must do:**
  - check the same rules as the API (FR1.2, FR6.4);
  - apply one 10-second timeout (D4);
  - tell the form's three failure banners apart (refined mockups' interaction spec);
  - never reach the database (FR5.2).
- **Your answers:** Q3 = A. At the gate you also approved AppShell as a separate component.

**Decision**

- **Five blocks:**
  - FeedbackRules: pure checks;
  - ApiClient: the only backend access, with two base URLs, the timeout, and five distinct submission results (R-05);
  - FeedbackForm and AnalyticsDashboard: the two pages;
  - AppShell: the header, the skip link, the routes, the `/` redirect and the not-found screen, using React Router.

**Consequences**

- **Positive:**
  - Checks, timeout and error mapping are written and tested once.
  - Pages are tested with ApiClient mocked (team practices).
  - Each banner message has its own result, so the form never has to guess (R-05).
- **Negative:** there are more files than one component per page.

**Alternatives Rejected**

- **One block per page (Q3 = B):** each page would repeat the timeout, the error mapping and the checks.

## ADR-005: Shared example files for the duplicated checks, owned by Unit 2

**Context**

- **Checks written twice:** several checks run in both JavaScript (FeedbackRules) and Python (FeedbackSubmission):
  - email in text (FR6.4);
  - length in code points (FR6.2, D5);
  - trimming and blank values (FR2.4, FR1.2);
  - the email format (FR6.3).
- **Your answers:** Q4 = A. At the gate you extended the shared list to every duplicated check (R-04) and gave it an owner and a format (R-07).

**Decision**

- **Owner:** Unit 2 (FeedbackSubmission) owns `shared/examples/`, created with Unit 2, which is built first.
- **The files:** `email-in-text.json`, `length.json`, `trimming.json` and `email-format.json`.
- **Format:** each file is a JSON list of examples. Every example has:
  - `input`;
  - `expected`, either `accept` or `reject`;
  - a short `reason`;
  - `field`, where a file covers more than one field.
- **Examples with no field:** an example with no `field` applies to every field its file covers. In `email-in-text.json`, an example with no `field` is checked against both the comment and the product.
- **Readers:** the Unit 2 pytest suite and the Unit 1 Vitest suite both read every file.
- **Where the rules live:** the rule texts stay in `requirements.md` (FR2.4, FR6.2 to FR6.4).

**Consequences**

- **Positive:** an example added once must pass in both languages, so the browser and the API cannot quietly disagree.
- **Negative:**
  - The rules themselves are still coded twice. A rule change means editing both implementations and the example file.
  - There is no CI, so a suite only proves the examples when someone runs it.
- **Local rule (set by the person):** both rules below are also written in the README.
  - A pull request that changes `shared/examples/` runs the Unit 1 and Unit 2 tests before it merges.
  - A pull request that changes `shared/schema.sql` runs the Unit 2 and Unit 3 tests before it merges.

**Alternatives Rejected**

- **Separate copies of the examples per suite (Q4 = B):** they drift.
- **Shared examples for email-in-text only:** the other duplicated checks could still disagree, which R-04 asked to close.

## ADR-006: The table is created by a separate, repeatable command that runs shared/schema.sql

**Context**

- **Team practices:** a schema script that is safe to run more than once, with no migration framework, owned by the submission side (FR2.5).
- **Your answers:** Q5 = A. At the gate you placed the definition in `shared/schema.sql` (R-01).

**Decision**

- **The command:** FeedbackSubmission ships a create-schema command, for example `python -m feedback_submission.create_schema`. It runs `shared/schema.sql`, which creates the feedback table only if it is missing.
- **When it runs:** the README runs it once for the development database.
- **In tests:** both apps' test setups load `shared/schema.sql` themselves for the test database. Unit 3 does not use Unit 2's command (ADR-002).
- **No schema changes from the apps:** the running apps never change the schema.

**Consequences**

- **Positive:**
  - Schema changes are explicit.
  - The apps need no rights to create tables.
  - Both test suites use the same definition.
- **Negative:** if the command is never run, the apps fail with a database error. The README and the 5xx message (FR2.6) must make the cause clear.

**Alternatives Rejected**

- **Create the table when the API starts (Q5 = B):** the API would need create rights, and two processes could race to create it.

## ADR-007: The product key is computed once, when feedback is saved

**Context**

- **The grouping rule:** products are grouped by trimming, collapsing inner spaces and lowercasing (FR6.1).
- **Already decided:** the requirements store the key with each row (FR2.5).

**Decision**

- **Who computes it:** only FeedbackSubmission computes `product_key`, and stores it beside `product`.
- **Who uses it:** FeedbackAnalytics groups by the stored key, compared byte for byte (ADR-008), and never recomputes it.

**Consequences**

- **Positive:** there is one implementation of the rule, and grouping on the read side stays simple.
- **Negative:** if the rule changes, existing rows need their keys recomputed by a one-off script.

**Alternatives Rejected**

- **Normalize at read time in analytics:** every query would apply string functions, and the rule would be written a second time.

## ADR-008: The feedback table's columns, types and collation

**Context**

- **What the reviewer found (R-03):** the table needed exact column names and types, an id that grows in saving order (the D3 tie-break), UTC times, and a comparison rule for `product_key` that does not merge accented and unaccented letters.
- **The problem with MySQL's default:** MySQL's default `utf8mb4` collation ignores accents, so "café" and "cafe" would be grouped together, against FR6.1.

**Decision**

You set the table at the gate. `shared/schema.sql` defines it:

| Column | Type and rule |
|--------|---------------|
| id | BIGINT UNSIGNED, AUTO_INCREMENT, PRIMARY KEY; grows in saving order, used for the tie-break |
| product | VARCHAR(100); as typed, after trimming |
| product_key | VARCHAR(300), indexed, COLLATE utf8mb4_bin; lower case with repeated spaces collapsed |
| email | VARCHAR(254) |
| comment | VARCHAR(1000) |
| rating | TINYINT, CHECK (rating BETWEEN 1 AND 5) |
| created_at | DATETIME(6); always UTC |

- **Nulls:** every column is NOT NULL.
- **Character set:** the table uses `utf8mb4`.

**Consequences**

- **Positive:**
  - "café" and "cafe" stay separate groups, while case and spacing are already removed from the key itself.
  - VARCHAR limits count characters, so they match the code-point limits in D5.
  - DATETIME(6) and the id keep "newest first" well defined.
  - The CHECK and NOT NULL constraints back up the API's validation at the database.
- **Negative:**
  - `utf8mb4_bin` compares exact bytes, so a key must be built the same way every time. FeedbackSubmission is its only builder (ADR-007).
  - MySQL enforces CHECK constraints only from version 8.0.16. On an older server the API's validation is the only guard, which the README must state.
- **Neutral:** the exact SQL is written in Unit 2's Code Generation.

**Alternatives Rejected**

- **Default `utf8mb4_0900_ai_ci` on `product_key`:** accent-insensitive, so it would merge "café" and "cafe".
- **TIMESTAMP for created_at:** MySQL converts TIMESTAMP using the session time zone, which makes "always UTC" depend on connection settings. DATETIME(6) stored as UTC avoids that.
