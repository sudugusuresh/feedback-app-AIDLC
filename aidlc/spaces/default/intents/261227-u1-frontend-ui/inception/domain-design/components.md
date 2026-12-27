# Component Catalogue: Product Feedback Application

**Inputs:** `requirements.md` (FR1 to FR6, NFR1 to NFR10), `stories.md` (US1.1 to US4.1, D1 to D6), `team-practices.md`, the refined mockups (`refined-mockups/` M1 to M9), the answers in `domain-design-questions.md` (Q1 to Q5), and the person's decisions at the Domain Design gate (review R-01 to R-08).
**Scope of this file:** the logical building blocks, who owns which data, and the shared schema and example files. Units Generation turns these into units of work. **Decided here at the person's request (R-02):** the submission and analytics sides are two separate FastAPI apps. API paths and request and response shapes come later, in Contract Design.

```yaml
components:
  - name: FeedbackSubmission
    summary: Accepts one feedback, checks it, and saves it to the shared feedback table.
    behaviour: >
      Runs as its own FastAPI app with its own port, settings loaded from .env (never hardcoded, NFR1), error handling in the standard error shape (NFR9), and CORS from configured origins (NFR2) (ADR-003).
      It trims product, email and comment (FR2.4), then applies every rejection rule in FR2.2:
      - missing, blank, null or wrongly typed fields;
      - a body that is empty or not JSON;
      - a rating that is not a JSON whole number from 1 to 5, so 4.0, true and "4" are rejected (D6);
      - length limits counted in Unicode code points: product 100, comment 1000, email 254 (FR6.2, D5);
      - the email format check (FR6.3);
      - an email address inside the comment or product (FR6.4, D2).
      Each invalid field gets its own message, and nothing is saved when any field fails.
      For a valid request it builds product_key (FR6.1), stores product as typed after trimming, sets created_at to the current UTC time on the server (NFR8), and writes exactly one row with a parameterized statement (NFR3). It answers "Feedback submitted".
      Repeat submissions from the same email are all stored (D6, requirements A5).
      When MySQL cannot be reached it answers 5xx in the standard error shape, and no partial row is written (FR2.6).
      It owns shared/schema.sql, the one table definition, and a create-schema command that runs that file. The running API never changes the schema (ADR-001, ADR-006).
      It owns the shared example files under shared/examples/, which its pytest suite and the FeedbackRules Vitest suite both read (ADR-005).
    responsibilities:
      - Validation of a submitted feedback (FR2.2, FR6.2, FR6.3, FR6.4)
      - Product name normalization at write time (FR6.1)
      - Writing feedback rows (FR2.3)
      - The table definition shared/schema.sql and the create-schema command (FR2.5)
      - The shared example files under shared/examples/
      - Its own app settings, port, error handling and CORS
    depends_on: []
    dependents:
      - component: ApiClient
        interaction: the form sends one feedback per submit
    external_dependencies:
      - name: MySQL (utf8mb4)
        kind: database
        purpose: stores feedback rows in the shared feedback table
    entities:
      - name: Feedback
        identifier: id
        attributes: [id, product, product_key, email, comment, rating, created_at]

  - name: FeedbackAnalytics
    summary: Answers read-only questions about the stored feedback, with no email in any answer.
    behaviour: >
      Runs as its own FastAPI app with its own port, settings from .env, error handling in the standard error shape and CORS from configured origins (ADR-003).
      It reads the feedback table with its own read-only, parameterized queries, relying only on the table definition in shared/schema.sql (FR3.7, NFR3). Its tests create the test table by loading that same file, and it imports no FeedbackSubmission code (ADR-002). It never writes, and write methods answer 405 in the standard error shape (AC2.4.3).
      Product-wise ratings (FR3.1):
      - one entry per product_key, compared byte for byte (utf8mb4_bin), so "café" and "cafe" stay different;
      - the display name is the product spelling from the group's most recent feedback, and a higher id wins a created_at tie (D3);
      - entries are ordered by count, highest first, then by display name A to Z.
      Overall rating: the mean of every individual rating, plus the total count (FR3.2). It is a value (average_rating, total_count) with no identity of its own, so it is not listed as an entity.
      Every average uses exact decimal arithmetic and is rounded half up to one decimal (D1).
      Feedback list (FR3.3, FR3.6):
      - up to 10 FeedbackListItem values for recent, high or low;
      - for high and low, equal ratings are newest first, with the D3 tie-break;
      - a missing filter means recent, and an unknown filter is a 4xx listing the three values.
      A list item carries only id, product, rating, comment and created_at, and never email (FR3.4, R-06).
      With no data it answers an empty product list, an overall rating of null with count 0, and an empty list (FR3.5). created_at is returned in ISO 8601 with a Z offset (NFR8).
      When MySQL cannot be reached it answers 5xx in the standard error shape, never an empty success (AC2.4.2).
    responsibilities:
      - Product-wise ratings (FR3.1)
      - Overall rating (FR3.2)
      - Filtered list of up to 10 feedbacks (FR3.3, FR3.6)
      - Keeping email out of every answer (FR3.4)
      - Valid empty answers (FR3.5)
      - Its own app settings, port, error handling and CORS
    depends_on: []
    dependents:
      - component: ApiClient
        interaction: the dashboard reads the three sections
    external_dependencies:
      - name: MySQL (utf8mb4)
        kind: database
        purpose: reads the shared feedback table (read-only)
      - name: shared/schema.sql
        kind: other
        purpose: the table definition owned by FeedbackSubmission; the analytics queries rely on it and the analytics tests load it to create the test table
    entities:
      - name: ProductRating
        identifier: product_key
        attributes: [product_key, display_name, feedback_count, average_rating]
        references:
          - entity: Feedback
            owned_by: FeedbackSubmission
            relationship: each ProductRating is derived from all Feedback rows that share its product_key; computed on every request, never stored
      - name: FeedbackListItem
        identifier: id
        attributes: [id, product, rating, comment, created_at]
        references:
          - entity: Feedback
            owned_by: FeedbackSubmission
            relationship: each FeedbackListItem is a read-only view of one Feedback row without its email; never stored

  - name: FeedbackRules
    summary: The browser-side copy of the submission checks, so the form can show messages before sending.
    behaviour: >
      Applies the same checks as FeedbackSubmission before anything is sent (FR1.2):
      - required and blank fields, after trimming;
      - length in Unicode code points (D5);
      - the email format (FR6.3);
      - an email address inside the comment or product (FR6.4, D2);
      - a rating chosen from 1 to 5.
      It returns one message per invalid field, using the texts in the refined mockups' interaction spec. The email-in-text text is exactly "Please remove the email address from this field."
      Its Vitest suite reads the same shared example files as the FeedbackSubmission pytest suite (ADR-005). It has no state and makes no network calls.
    responsibilities:
      - Browser-side validation rules for the feedback form
      - Character counting in code points for the live counts
    depends_on: []
    dependents:
      - component: FeedbackForm
        interaction: checks the fields on submit and as they change
    external_dependencies:
      - name: shared/examples/
        kind: other
        purpose: the shared example files, owned by FeedbackSubmission, that the Vitest suite reads
    entities: []

  - name: ApiClient
    summary: The only place the React app talks to the backend.
    behaviour: >
      Reads two base URLs from the React app's own environment variables, one for the submission API and one for the analytics API (ADR-003, AC3.1.4). It never touches the database (FR5.2, project rule).
      Every call is abandoned after 10 seconds (D4).
      A submission call returns exactly one of five distinct results (R-05), one for each thing the form shows:
      - success: the form shows "Feedback submitted";
      - field errors: the standard error shape naming one or more form fields; each message goes under its field;
      - could not submit: the API could not be reached, or answered 5xx; the form shows "Your feedback could not be submitted. Please try again.";
      - timeout: no answer within 10 seconds; the form shows "The server took too long to answer. Please try again.";
      - not confirmed: any other error that names no form field, such as a 4xx without a field, a 404 or 405, or a body not in the standard error shape; the form shows "Something went wrong. Your feedback was not confirmed. Please try again.".
      Analytics calls return data, could not load, or timeout, per section.
      The rating is sent as a JSON whole number (D6). An email field in an analytics answer is never passed on to the pages (AC3.4.3).
    responsibilities:
      - Sending a feedback and reading the three dashboard sections
      - The two base URL settings and the 10-second timeout
      - Turning every answer into one distinct result
    depends_on:
      - component: FeedbackSubmission
        interaction: send one feedback (HTTP POST to the submission app)
        style: sync
      - component: FeedbackAnalytics
        interaction: read product ratings, the overall rating and the feedback list (HTTP GET to the analytics app)
        style: sync
    dependents:
      - component: FeedbackForm
        interaction: submits a feedback
      - component: AnalyticsDashboard
        interaction: loads the three sections
    external_dependencies: []
    entities: []

  - name: FeedbackForm
    summary: The feedback page with its fields, messages, banners and busy state.
    behaviour: >
      Shows the four fields and the rating choice, with the live counts (refined mockups M1 to M5).
      It checks with FeedbackRules on Submit, then as fields change, and goes back to checking only on Submit after a success.
      While a request runs (FR1.5):
      - the text fields are read-only and rating changes are ignored;
      - Submit has aria-disabled and ignores clicks and Enter;
      - the form has aria-busy;
      - "Submitting..." is announced.
      It shows the message for each of ApiClient's five submission results, keeps everything typed on any failure (FR1.4), and clears the form on success (FR1.3). Banner and focus rules follow the refined mockups' interaction spec.
    responsibilities:
      - Form state, checking, submitting and the success or failure display
    depends_on:
      - component: FeedbackRules
        interaction: field checks and character counts
        style: sync
      - component: ApiClient
        interaction: send the feedback
        style: sync
    dependents:
      - component: AppShell
        interaction: shown at /feedback
    external_dependencies: []
    entities: []

  - name: AnalyticsDashboard
    summary: The analytics page with the overall rating, the product table and the filtered feedback list.
    behaviour: >
      Loads three sections independently, each with its own loading, empty and error state and its own "Try again" (FR4.4, AC3.6.3).
      Shows averages exactly as the API returns them, always with one decimal (D1), and dates in the browser's local time (NFR8).
      The filter offers Recent, High and Low, with Recent first. On a filter change only the list reloads, and the result of the last choice wins (AC3.5.3).
      Comments over 200 characters are cut, with "Show more". All text is rendered as text, never as HTML (NFR3), and no email is shown (FR4.5).
    responsibilities:
      - Dashboard sections, the filter and their states
    depends_on:
      - component: ApiClient
        interaction: load the three sections
        style: sync
    dependents:
      - component: AppShell
        interaction: shown at /analytics
    external_dependencies: []
    entities: []

  - name: AppShell
    summary: The shared header, the skip link and the page addresses.
    behaviour: >
      Shows the header with "Give feedback" and "Analytics", with the current page marked (FR5.1).
      Routes /feedback and /analytics, sends / to /feedback by replacing the history entry, and shows "Page not found" for any other address.
      Routing uses React Router, which the person approved. There is no login on any page.
      The person approved AppShell as a separate component.
    responsibilities:
      - Navigation and routing between the two pages and the not-found screen
    depends_on:
      - component: FeedbackForm
        interaction: renders it at /feedback
        style: sync
      - component: AnalyticsDashboard
        interaction: renders it at /analytics
        style: sync
    dependents: []
    external_dependencies:
      - name: React Router
        kind: other
        purpose: client-side routes for /feedback, /analytics, the / redirect and the not-found screen
    entities: []
```

## Component Diagram

```mermaid
graph TD
  AppShell -->|renders at /feedback| FeedbackForm
  AppShell -->|renders at /analytics| AnalyticsDashboard
  FeedbackForm -->|field checks| FeedbackRules
  FeedbackForm -->|send feedback| ApiClient
  AnalyticsDashboard -->|load sections| ApiClient
  ApiClient -->|POST to submission app| FeedbackSubmission
  ApiClient -->|GET from analytics app| FeedbackAnalytics
  FeedbackSubmission -->|writes| DB[(MySQL feedback table)]
  FeedbackAnalytics -.->|reads only| DB
  FeedbackSubmission -->|owns| SCHEMA[shared/schema.sql]
  FeedbackAnalytics -.->|relies on| SCHEMA
```

<!-- Text fallback: AppShell renders FeedbackForm at /feedback and AnalyticsDashboard at /analytics. FeedbackForm uses FeedbackRules for checks and ApiClient to send. AnalyticsDashboard uses ApiClient to load. ApiClient calls the FeedbackSubmission app (POST) and the FeedbackAnalytics app (GET). FeedbackSubmission writes the MySQL feedback table and owns shared/schema.sql; FeedbackAnalytics only reads the table and relies on shared/schema.sql. The database and the schema file are external dependencies, not components. -->

The database and the schema file are drawn for clarity. They are dependencies, not components. The dotted lines are the only coupling between the two backend apps: the table and its definition file, never code (ADR-002).

## Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|-----------|---------|------------|------------|----------------|
| FeedbackSubmission | Separate app: check and save one feedback; own the schema and shared example files | none | ApiClient | Feedback |
| FeedbackAnalytics | Separate app: read-only ratings and lists, never with email | none (relies on shared/schema.sql) | ApiClient | ProductRating, FeedbackListItem (derived, not stored); the overall rating is a value, not an entity |
| FeedbackRules | Browser-side copy of the submission checks | none | FeedbackForm | none |
| ApiClient | The only backend access from the UI; two base URLs; 10-second timeout; five distinct submission results | FeedbackSubmission, FeedbackAnalytics | FeedbackForm, AnalyticsDashboard | none |
| FeedbackForm | Feedback page and its states | FeedbackRules, ApiClient | AppShell | none |
| AnalyticsDashboard | Analytics page and its three sections | ApiClient | AppShell | none |
| AppShell | Header, skip link, routes, not-found screen | FeedbackForm, AnalyticsDashboard | none | none |

## Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|--------|------------------|------------|------------|------------|
| Feedback | FeedbackSubmission | id | id, product, product_key, email, comment, rating, created_at | none |
| ProductRating | FeedbackAnalytics | product_key | product_key, display_name, feedback_count, average_rating | Feedback: derived from every row with that product_key |
| FeedbackListItem | FeedbackAnalytics | id | id, product, rating, comment, created_at | Feedback: one row without its email |

Only Feedback is stored, and only FeedbackSubmission writes it. The two analytics read models, and the overall rating value (average_rating and total_count over every row), are computed on each request. FeedbackListItem is the shape that keeps email out of the list (FR3.4): it has no email attribute at all.

## The feedback table (shared/schema.sql)

Set by the person (review R-03). FeedbackSubmission owns `shared/schema.sql`, and it is the only definition of the table (R-01).
- Its create-schema command runs this file, creating the table only if it is missing (FR2.5).
- The pytest suites of both apps load the same file to create the test table.
- FeedbackAnalytics imports no FeedbackSubmission code.

| Column | Type | Rule |
|--------|------|------|
| id | BIGINT UNSIGNED, AUTO_INCREMENT, PRIMARY KEY | Grows in saving order; the tie-break for equal created_at (D3) |
| product | VARCHAR(100) | As typed, after trimming (FR2.4) |
| product_key | VARCHAR(300), indexed, COLLATE utf8mb4_bin | Lower case with repeated spaces collapsed (FR6.1); compared byte for byte, so "café" and "cafe" stay different |
| email | VARCHAR(254) | After trimming; never returned by the analytics app |
| comment | VARCHAR(1000) | After trimming |
| rating | TINYINT, CHECK (rating BETWEEN 1 AND 5) | Whole number 1 to 5 |
| created_at | DATETIME(6) | Always UTC, set by the server |

All columns are NOT NULL, and the table uses `utf8mb4`. VARCHAR lengths in MySQL count characters, so the 100 and 1000 limits match the code-point counting in D5. The exact SQL is written in Unit 2's Code Generation from this table.

## Shared example files (shared/examples/)

Set by the person (reviews R-04 and R-07).
- **Ownership:** FeedbackSubmission (Unit 2) owns these files. They are created with Unit 2, which is built first.
- **Readers:** the FeedbackSubmission pytest suite reads them, and so does the FeedbackRules Vitest suite in Unit 1. Adding an example once makes both sides prove it.
- **Format:** each file is a JSON list, and every example has:
  - `input`: the text to check;
  - `expected`: `accept` or `reject`;
  - `reason`: a short reason.

  Files that cover more than one field also give `field`: `product`, `email` or `comment`. An example with no `field` applies to every field its file covers, so in `email-in-text.json` it is checked against both the comment and the product.
- **Local rule (no CI):** the README states it as well.
  - A pull request that changes `shared/examples/` runs the Unit 1 and Unit 2 tests before it merges.
  - A pull request that changes `shared/schema.sql` runs the Unit 2 and Unit 3 tests before it merges.

| File | Covers | Examples include |
|------|--------|------------------|
| `email-in-text.json` | FR6.4: an email address inside the comment or product | The 5 rejected and 4 accepted texts in FR6.4 |
| `length.json` | FR6.2 and D5: limits in Unicode code points after trimming | product of 100 (accept) and 101 (reject); comment of 1000 (accept) and 1001 (reject) emoji; email of 254 (accept) and 255 (reject) |
| `trimming.json` | FR2.4 and FR1.2: spaces at the edges, and blank values | "  Phone X  " (accept, stored trimmed); "   " (reject, blank); 100 characters plus edge spaces (accept) |
| `email-format.json` | FR6.3: the email format check | "ravi@example.com" (accept); "bob@", "bob.example.com" and "ravi@example" (reject: no @, or no dot in the domain) |

## External Dependencies

| Component | Dependency | Kind | Purpose |
|-----------|------------|------|---------|
| FeedbackSubmission | MySQL (utf8mb4) | database | writes the shared feedback table |
| FeedbackAnalytics | MySQL (utf8mb4) | database | reads the shared feedback table |
| FeedbackAnalytics | shared/schema.sql | other | the table definition it relies on and loads in its tests |
| FeedbackRules | shared/examples/ | other | the shared example files its tests read |
| AppShell | React Router | other | client-side routes (approved at Refined Mockups) |

The MySQL connection details are asked of the person when they are first needed, in Unit 2 Code Generation. They are read only from an uncommitted `.env` and are never hardcoded (project rules). Each app has its own settings, so Units Generation decides whether the two apps share one `.env` or have one each.

## Rationale

| Component | Why it is a separate building block |
|-----------|-------------------------------------|
| FeedbackSubmission | **Distinct concern and data ownership.** It is the only writer, and it owns the table definition and every rejection rule. It changes when input rules change. It runs as its own app (R-02). |
| FeedbackAnalytics | **Distinct concern.** It reads and never writes, and its grouping, rounding, ordering and filter rules change for different reasons than input checks. It runs as its own app (R-02) and is coupled to the writer only through the table and `shared/schema.sql` (R-01). |
| FeedbackRules | **Distinct change rate and testability.** These are pure rules with no UI or network, tested against the shared example files. They change exactly when FR2.2 or FR6 change. |
| ApiClient | **Distinct concern.** It is the one boundary to both apps: two base URLs, the timeout, and five distinct submission results. Pages never call `fetch` directly (Q3). |
| FeedbackForm | **Distinct page.** It has its own state and lifecycle: busy, banners and focus. |
| AnalyticsDashboard | **Distinct page.** It has three independently loading sections and the filter. |
| AppShell | **Cross-page concerns.** The header, routes, `/` redirect and not-found screen belong to neither page. The person approved it as a separate component. |

### Boundary options considered

**Reading the shared table (Q1, R-01)**
- Option A, own read queries plus a shared table definition:
  - pros: no shared code, so each app is built and tested on its own;
  - cons: two sets of SQL rely on the same columns;
  - reversibility: easy.
- Option B, one shared data-access module:
  - pros: less duplicated SQL;
  - cons: the analytics app cannot be built without the submission code.
- **Chosen: A.** The table definition lives in `shared/schema.sql`, so both test suites check against the same columns. See ADR-002.

**One app or two (R-02)**
- Option A, two FastAPI apps:
  - pros: matches Q2's separate settings, error handling and CORS, and either app can be run and tested alone.
  - cons: two processes to start, and two base URLs in the UI.
- Option B, one app with two routers:
  - pros: one process.
  - cons: settings, error handling and CORS would be app-level and shared, which goes against Q2.
- **Chosen: A, two apps.** See ADR-003.

**UI split (Q3)**
- Option A, separate rules, client, page and shell blocks:
  - pros: checks, timeout and error mapping are written and tested once.
- Option B, one block per page:
  - pros: fewer files.
  - cons: checks and network code repeated in each page.
- **Chosen: A.** See ADR-004.

### Alternatives rejected

- **One FeedbackService for writing and reading:** rejected. The request names separate submission and analytics units with different rules and change rates (ADR-001).
- **A stored summary table for ratings:** rejected. At local scale (NFR6: up to 10,000 rows within 1 second), computing on each request is simpler and can never be stale. Storing it would also make the analytics side write, which FR3.7 forbids.
