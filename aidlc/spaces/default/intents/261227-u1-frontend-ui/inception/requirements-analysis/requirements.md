# Requirements: Product Feedback Application

## Intent Analysis

**Goal** [desc]: collect product feedback from anyone, with no login, and show rating insights to anyone who opens a public dashboard.

- **Type**: new application (greenfield).
- **Scope**: multi-component. There are three units of work: a React UI, a FastAPI submission API and a FastAPI analytics API. All of them share one MySQL table.
- **Complexity**: standard. The request is clear. The open points were the four assumptions the person asked to confirm, plus display, limit and ordering details. All of them were settled in `requirements-analysis-questions.md` (Q1–Q8).
- **Business value**: product owners see, at a glance, how each product is rated and what people recently said, without needing access to the database.
- **Working practices**: these requirements follow the team practices affirmed in `inception/practices-discovery/team-practices.md`.
  - Test-after testing, with no coverage floor. Coverage is still reported.
  - API tests run against a separate MySQL test database.
  - Python is formatted with Black and linted with Ruff.
  - The UI is JavaScript with Prettier and ESLint, tested with Vitest and React Testing Library.
  - Everything runs locally with no Docker.
  - Changes reach `main` by pull request.

**Units of work** [desc]:

| Unit | Name | Depends on |
|------|------|------------|
| Unit 1 | Frontend UI (ReactJS) | Unit 2, Unit 3 |
| Unit 2 | Feedback Submission API (FastAPI) | none |
| Unit 3 | Feedback Analytics API (FastAPI) | Unit 2's table |

Build order is Unit 2, then Unit 3, then Unit 1. The API contracts are agreed before the UI is built [desc].

## Functional Requirements

### FR1 Feedback page (Unit 1)

- **FR1.1** The feedback page shall have four fields, all mandatory [desc]:
  - product name (free text);
  - email;
  - feedback comment;
  - rating, offering only the whole numbers 1 to 5 [Q1].
- **FR1.2** Before sending, the feedback page shall check each field and show a message beside it that names the field and how to fix it [desc]. A field fails when it is:
  - empty, or holds only spaces;
  - over its length limit (FR6.2);
  - an email that does not match the format (FR6.3);
  - a rating with nothing selected;
  - a comment or product name that contains an email address. The detection rule, examples and message are defined in FR6.4 (added at User Stories, Q5).

  Nothing is sent while any field is invalid.
- **FR1.3** When the submission API accepts the feedback, the page shall show the message "Feedback submitted" and clear the form, ready for the next entry [desc].
- **FR1.4** When the submission fails, the page shall show a clear error message and keep everything the user typed [desc]. Failures include:
  - a validation error returned by the API, which the page shows next to the field the API names;
  - a server error;
  - the API cannot be reached;
  - the request takes longer than 10 seconds. The page then shows an error with a retry option (`stories.md` D4) [user-stories review R-02].
- **FR1.5** While a submission is in progress, the page shall disable the submit control, so that one click creates exactly one feedback record [assumption].

**Acceptance criteria**

- **AC-FR1.a**
  - Given the feedback page is open,
  - When the user enters a product, a valid email, a comment and rating 4, then submits,
  - Then "Feedback submitted" is shown, the form is empty, and one new feedback record exists.
- **AC-FR1.b**
  - Given the comment field holds only spaces,
  - When the user submits,
  - Then a message beside the comment field says the comment is required, no request is sent, and the other fields keep their values.
- **AC-FR1.c**
  - Given the submission API is not running,
  - When the user submits a valid form,
  - Then an error message says the feedback could not be submitted and to try again, and all four fields keep their values.
- **AC-FR1.d**
  - Given the API rejects the email,
  - When the response arrives,
  - Then the API's message is shown beside the email field and the form keeps its values.
- **AC-FR1.e**
  - Given a submission is in progress,
  - When the user clicks submit again,
  - Then no second request is sent.

### FR2 Feedback Submission API (Unit 2)

- **FR2.1** The submission API shall provide one POST endpoint that takes `product`, `email`, `comment` and `rating` as JSON [desc].
- **FR2.2** The endpoint shall reject a request with a 4xx status, and save nothing, when any of the four fields is [desc]:
  - missing;
  - blank or whitespace-only;
  - of the wrong type;
  - over its length limit (FR6.2);
  - an email that fails the format check (FR6.3);
  - a rating that is not a whole number from 1 to 5 [Q1]. This includes 0, 6, 3.5, `"4"` given as text, and null. A rating must be a JSON whole number, so 4.0 and `true` are also rejected (`stories.md` D6) [user-stories review R-06];
  - a comment or product name that contains an email address (FR6.4) [user-stories Q5].

  The response shall list each invalid field with a clear, human-readable message.
- **FR2.3** For a valid request, the endpoint shall save one row and return a success status with the message "Feedback submitted" [desc]. The row holds the trimmed values and a `created_at` timestamp that the server sets in UTC [desc].
- **FR2.4** Before validating and saving, the endpoint shall trim leading and trailing whitespace from `product`, `email` and `comment` [assumption]. The product name is otherwise stored as the user typed it, so its original spelling is available for display (FR3.1, FR6.1).
- **FR2.5** Unit 2 shall own the `feedback` table schema [desc]. The table has:
  - a generated ID;
  - product name;
  - normalized product key (FR6.1);
  - email;
  - comment;
  - rating;
  - `created_at`.

  An idempotent schema script shall create the table, so running it twice is safe and changes nothing the second time [team-practices.md].
- **FR2.6** When the database cannot be reached, the endpoint shall return a 5xx status with a clear "feedback could not be saved, try again later" message, and no partial row shall be written [assumption].

**Acceptance criteria**

- **AC-FR2.a**
  - Given a valid body with rating 5,
  - When it is POSTed,
  - Then the response is a success with "Feedback submitted", and the table holds one new row with a UTC `created_at`.
- **AC-FR2.b**
  - Given a body with no `email`,
  - When it is POSTed,
  - Then the response is 4xx, names `email` as required, and no row is added.
- **AC-FR2.c**
  - Given a body with rating 6, or with rating 3.5,
  - When it is POSTed,
  - Then the response is 4xx and says the rating must be a whole number from 1 to 5.
- **AC-FR2.d**
  - Given a product name of 101 characters,
  - When it is POSTed,
  - Then the response is 4xx and names the 100-character limit.
- **AC-FR2.e**
  - Given the schema script has already run,
  - When it runs again,
  - Then it succeeds and the existing rows are unchanged.

### FR3 Feedback Analytics API (Unit 3)

- **FR3.1** The analytics API shall return product-wise ratings, one entry per product group (FR6.1) [desc]. Each entry has:
  - the display name, which is the spelling from the group's most recent feedback [Q3];
  - the feedback count;
  - the average rating, rounded to one decimal place [Q5].

  Entries are ordered by feedback count, highest first. Equal counts are ordered by display name, A to Z [Q6].
- **FR3.2** The analytics API shall return the overall rating: the mean of every individual rating, rounded to one decimal place, together with the total feedback count [desc][Q5].
- **FR3.3** The analytics API shall return up to 10 feedbacks for one of three filters [desc][Q2]:
  - `recent`: newest `created_at` first;
  - `high`: highest rating first;
  - `low`: lowest rating first.

  For `high` and `low`, feedbacks with equal ratings are ordered newest first. Each item holds product (as submitted), rating, comment and `created_at` [Q4].
- **FR3.4** No analytics response shall contain the email address, in any field [desc][Q4].
- **FR3.5** When there is no feedback, every analytics endpoint shall return a success status with a valid empty result [desc]:
  - an empty product list;
  - an overall rating of `null` with a count of 0;
  - an empty feedback list.
- **FR3.6** An unknown filter value shall be rejected with a 4xx status and a message listing `recent`, `high` and `low` [assumption]. When no filter is given, `recent` is used [assumption].
- **FR3.7** The analytics API shall only read the `feedback` table [desc]. It provides no endpoint that creates, changes or deletes data.

**Acceptance criteria**

- **AC-FR3.a**
  - Given ratings 5, 4 and 4 for "Phone X" and rating 2 for "phone  x ",
  - When product-wise ratings are requested,
  - Then there is one entry with count 4, average 3.8, and the display name taken from the most recent of those four.
- **AC-FR3.b**
  - Given 12 feedbacks,
  - When the `recent` filter is requested,
  - Then exactly the 10 newest are returned, newest first.
- **AC-FR3.c**
  - Given two feedbacks rated 5, created at 10:00 and at 11:00,
  - When the `high` filter is requested,
  - Then the 11:00 feedback comes before the 10:00 feedback.
- **AC-FR3.d**
  - Given an empty table,
  - When each analytics endpoint is called,
  - Then each returns a success status with the empty values described in FR3.5.
- **AC-FR3.e**
  - Given any data,
  - When any analytics endpoint is called,
  - Then no response body contains an email address.

### FR4 Analytics page (Unit 1)

- **FR4.1** The analytics page shall show a table of the product-wise ratings from FR3.1, in the order the API returns them [desc]. Each row shows product name, feedback count and average rating.
- **FR4.2** The analytics page shall show the overall rating across all products and the total feedback count [desc].
- **FR4.3** The analytics page shall show the list of up to 10 feedbacks [desc][Q4]:
  - a filter control offers Recent, High and Low, with Recent selected when the page opens;
  - changing the filter reloads the list.
  - each entry shows product, rating, comment and the date submitted, displayed in the browser's local time.
- **FR4.4** The analytics page shall show three distinct states [desc][assumption]:
  - **Loading**: shown while data is being fetched.
  - **Empty**: "No feedback yet". The overall rating is shown as "–", not 0.
  - **Error**: says the data could not be loaded, with a way to try again. A request that takes longer than 10 seconds is treated as an error (`stories.md` D4) [user-stories review R-02].
- **FR4.5** The analytics page shall never show an email address [desc][Q4].
- **FR4.6** The analytics page shall load its data when it opens and when the filter changes [assumption]. It does not refresh on a timer.

**Acceptance criteria**

- **AC-FR4.a**
  - Given there is no feedback,
  - When the analytics page opens,
  - Then it shows "No feedback yet", an empty product table, and "–" as the overall rating.
- **AC-FR4.b**
  - Given feedback exists,
  - When the user picks "Low",
  - Then the list shows up to 10 entries with the lowest rating first.
- **AC-FR4.c**
  - Given the analytics API is not running,
  - When the analytics page opens,
  - Then an error message is shown instead of a blank page.

### FR5 Navigation and access (Unit 1)

- **FR5.1** The feedback page and the analytics page shall both be reachable without login, and each shall link to the other [desc].
- **FR5.2** The UI shall get all its data only through the backend APIs. It never opens a connection to the database [desc][project.md].

### FR6 Shared data rules (Units 2 and 3)

- **FR6.1** Products shall be grouped by a normalized key, built from the product name by [desc][Q3]:
  1. trimming leading and trailing whitespace;
  2. collapsing every run of inner whitespace into a single space;
  3. lowercasing.

  So "iPhone 15", " iphone   15 " and "IPHONE 15" form one group. Unit 2 stores the key with each row (FR2.5), and Unit 3 groups by it.
- **FR6.2** Length limits shall be [Q7]:
  - product name: 1–100 characters;
  - comment: 1–1000 characters;
  - email: up to 254 characters.

  Lengths are measured after trimming, in Unicode code points, so a simple emoji counts as 1. The form, the submission API and the database (MySQL `utf8mb4`) all count the same way, and the UI and the submission API enforce the same limits.
- **FR6.3** The email check shall be a format check only (local part `@` domain with a dot) [Q8]. No DNS or mailbox check is made, and no email is ever sent.
- **FR6.4** A comment or product name shall be rejected when it contains an email address, because the dashboard is public [user-stories Q5]. Added at User Stories; `inception/user-stories/stories.md` D2 holds the full definition.
  - **Detection**: the text contains an email address when it has, with no spaces in between:
    1. one or more letters, digits or `.` `_` `%` `+` `-` characters;
    2. then `@`;
    3. then a domain made only of letters, digits, hyphens and dots, with at least one dot, ending in 2 or more letters [user-stories review R-12].

    Case is ignored.
  - **Rejected examples**:
    - "contact me at ravi@example.com"
    - "RAVI@EXAMPLE.CO.IN"
    - "(ravi.k+test@example.com)"
    - "ravi@my-site.com"
    - "ravi@site123.com"
  - **Accepted examples**:
    - "meet @ 5pm"
    - "follow @brand"
    - "ravi@localhost"
    - "ravi at example dot com"
  - **Message**: "Please remove the email address from this field.", attached to the field that contains it.
  - **Shared tests**: the form and the submission API use this same rule, and their tests use one shared example list. Both lists apply to the comment and to the product name.
  - **Single home**: this is the one full statement of the rule and its examples. `stories.md` D2 points here and does not repeat them.

## Non-Functional Requirements

- **NFR1 Secrets handling** [desc][project.md]:
  - MySQL connection details (host, port, user, password, database) are read at runtime from a `.env` file;
  - `.env` is listed in `.gitignore` and never committed;
  - a committed `.env.example` holds placeholder values only;
  - no credential appears in source code, tests or documentation.
- **NFR2 CORS** [desc][team-practices.md]:
  - the APIs allow cross-origin requests only from the configured frontend origin(s), read from configuration (the local React dev server by default) and never a wildcard;
  - a request from an origin that is not configured gets no CORS allow header.
- **NFR3 Injection safety** [assumption]:
  - all database access uses parameterized queries or the ORM's bound parameters;
  - the UI renders product names and comments as plain text, never as HTML, so `<script>` typed into a comment is displayed literally.
- **NFR4 Automated tests per unit** [desc][team-practices.md]:
  - Units 2 and 3 have pytest suites using FastAPI's TestClient, run against a separate MySQL test database. They cover the valid case, every rejection rule in FR2.2, the ordering rules, and the empty-data responses.
  - Unit 1 has Vitest + React Testing Library tests with the API calls mocked. They cover validation messages, success, failure with input kept, and the three page states.
  - Coverage is reported for every unit, with no minimum.
- **NFR5 Local run** [desc][team-practices.md]: a root `README.md` gives steps from a clean checkout:
  - create the MySQL database(s);
  - fill in `.env`;
  - run the schema script;
  - start the API(s) with uvicorn;
  - start the UI with npm;
  - run each unit's tests.

  Following the steps on a fresh machine with Python, Node.js and MySQL installed produces a working app.
- **NFR6 Responsiveness at local scale** [assumption]: with up to 10,000 feedback rows on a developer machine, each API call completes within 1 second.
- **NFR7 Accessibility** [assumption]:
  - every form field has a visible label;
  - each validation message is linked to its field for screen readers;
  - the rating can be chosen with the keyboard;
  - error and success messages are not shown by colour alone.
- **NFR8 Time handling** [assumption]: `created_at` is stored in UTC. The analytics API returns it in ISO 8601 with a `Z` offset, and the UI shows it in the browser's local time zone.
- **NFR9 Consistent error format** [desc][assumption]: every 4xx and 5xx response from both APIs has the same JSON shape, giving a human-readable message and, for validation errors, the field each message belongs to. The UI relies on that shape (FR1.4).
- **NFR10 Code quality** [team-practices.md]:
  - Python code passes Black and Ruff;
  - JavaScript code passes Prettier and ESLint (React and React Hooks plugins);
  - both checks run locally before each pull request is merged.

## Constraints

- **Tech stack** [desc]: ReactJS frontend in JavaScript [Q7 of practices-discovery], Python FastAPI backend, MySQL with one shared `feedback` table.
- **Units of work** [desc]: exactly three units, built in the order Unit 2, Unit 3, Unit 1, with API contracts agreed before the UI.
- **Credentials** [desc][project.md]: the person is asked for the MySQL connection details when they are first needed, during Code Generation of Unit 2. They are never invented or hardcoded.
- **No login** [desc]: no page or endpoint requires authentication.
- **Delivery** [team-practices.md]: local machine only, with no Docker. Changes reach `main` through GitHub pull requests. There is no CI pipeline.

## Assumptions

Each assumption carries its reason and can be corrected at the approval gate.

- **A1** [assumption] Trimming leading and trailing spaces before saving (FR2.4) is safe and expected. Whitespace at the edges carries no meaning, and without trimming the blank check would be inconsistent.
- **A2** [assumption] When two feedbacks share the same `created_at`, the one saved later (higher ID) is treated as newer. This makes "newest first" deterministic without adding a visible rule.
- **A3** [assumption] A missing filter means `recent` (FR3.6). That matches the page's default selection.
- **A4** [assumption] The dashboard loads on open and on filter change only (FR4.6). It is a simple, local, low-traffic tool, so auto-refresh adds nothing.
- **A5** [assumption] No rate limiting or anti-spam on the public form. The app runs locally only, and cloud deployment is out of scope.
- **A6** [assumption] Feedback is kept indefinitely. Editing and deleting are out of scope, and no retention rule was given.
- **A7** [assumption] The local-scale performance target (NFR6) is enough for a locally run tool.
- **A8** [assumption] Comments and product names may contain any Unicode text, including emoji. Lengths count characters, not bytes, and the table uses `utf8mb4`.
- **A9** [person, user-stories review R-11] A retry after the 10-second timeout can save the same feedback twice, when the first attempt reached the server but answered late. This is accepted as a known limit for version 1: no double-save protection is added. It is rare, because local calls are expected to finish well within the timeout (NFR6).

## Out of Scope

- Login, user accounts and user roles [desc]
- Editing or deleting feedback [desc]
- Cloud deployment and any shared environment [desc]
- Sending email to submitters, or checking that an email address really exists [Q8]
- Rate limiting, CAPTCHA and spam filtering [assumption A5]
- Dashboard auto-refresh, paging beyond 10 feedbacks, search, and export
- A CI pipeline [team-practices.md]

## Open Questions

- **OQ1**: Do Units 2 and 3 run as one FastAPI application with two routers, or as two separate services? This affects how many uvicorn processes the README starts and where CORS is configured. Units Generation decides. **Closed at Domain Design (ADR-003):** two separate FastAPI apps.
- **OQ2**: The exact endpoint paths, request and response shapes, and status codes are settled in Contract Design, before the UI is built [desc]. **Closed at Contract Design:** see `contract-summary.md`.
- **OQ3**: The MySQL connection details (host, port, user, database names for development and test) are asked of the person when Unit 2's code is generated [project.md].

## Sources

- `[desc]` Initial description: the person's request, recorded in `project-description.json`.
- `[Q1]`–`[Q8]`: answers in `inception/requirements-analysis/requirements-analysis-questions.md`. Every answer was A (the recommended option).
- `[team-practices.md]`: `inception/practices-discovery/team-practices.md`, the practices affirmed at Practices Discovery.
- `[project.md]`: `aidlc/spaces/default/memory/project.md`, the Mandated and Forbidden rules affirmed at Practices Discovery.
- `[assumption]`: assumptions made in this stage, listed under Assumptions.
