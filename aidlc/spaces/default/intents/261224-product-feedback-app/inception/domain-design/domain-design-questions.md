# Domain Design Questions

## Context

- **What this stage decides:** the logical building blocks (components) of the system and who owns each piece of data. Whether Units 2 and 3 run as one FastAPI app or two is not decided here; Units Generation settles that (requirements OQ1).
- **Already settled, not asked again:**
  - one shared MySQL `feedback` table whose schema the submission API owns;
  - the analytics API only reads that table;
  - the UI talks only to the APIs;
  - the validation rules (FR2.2, FR6.1 to FR6.4, D2 to D6);
  - the standard error shape (NFR9);
  - the 10-second timeout (D4).

Fill in each `[Answer]:` with a letter, or with your own words for X.

## Q1. [Architect] How should the analytics side read the shared feedback table?
The request says the analytics API has read-only GET endpoints "on the same table" that the submission API owns. The two sides can share code for this or stay apart.

A. The analytics component writes its own read-only queries against the table. The submission component owns the table's schema, and the column names are written down as a schema contract that analytics relies on. No code is shared between them, so each unit can be built and tested on its own (recommended)
B. The submission component provides one data-access module, with both write and read functions, and the analytics component imports it. Less duplicated SQL, but the analytics unit cannot be built without the submission unit's code
X. Other (please specify)

[Answer]: A

## Q2. [Architect] Where should the backend's shared plumbing live?
Both APIs need the same things: reading the MySQL settings from `.env`, opening a database connection, the standard error shape (NFR9), and CORS from configuration (NFR2).

A. A small shared backend component, for example "ApiFoundation", owns settings, the database connection, the error shape and CORS. Both APIs use it, so the error shape cannot drift between them (recommended)
B. Each API keeps its own copy of these pieces. The two stay fully separate, but the error shape and settings are written twice and can drift
X. Other (please specify)

[Answer]: B

## Q3. [Architect] How should the React app be split into building blocks?
The UI has the form, the dashboard and the shared header (`mockups.md`), and it must check the same rules as the API before sending (FR1.2, FR6.4).

A. Four blocks:
   - FeedbackForm: the form page and its states.
   - AnalyticsDashboard: the three sections and the filter.
   - ApiClient: the base URL from the environment, the 10-second timeout, and reading the error shape.
   - FeedbackRules: the browser-side checks for required fields, length in code points, email format, and email in text.
   Pages never call `fetch` directly (recommended)
B. Two blocks: one per page, each with its own calls and checks inside it
X. Other (please specify)

[Answer]: A

## Q4. [Developer] Where should the shared example list for the email-in-text rule live?
You asked for one shared example list used by both the form tests and the API tests (FR6.4). The form is tested in JavaScript (Vitest) and the API in Python (pytest).

A. One JSON file in the repository, for example `shared/email-in-text-examples.json`. Both test suites read it, so a new example is added once and both sides must pass it (recommended)
B. Two copies, one in each test suite, kept in step by hand
X. Other (please specify)

[Answer]: A

## Q5. [Developer] How should the feedback table be created?
The submission side owns the schema and creates it with a script that is safe to run more than once, with no migration framework (team practices). The test database needs the same table.

A. A separate command, for example `python -m feedback_submission.create_schema`. The README runs it once for the development database, and the API tests run it for the test database before they start. The API itself never changes the schema (recommended)
B. The submission API creates the table automatically when it starts, if the table is missing
X. Other (please specify)

[Answer]: A
