# User Stories

**Source:** `inception/requirements-analysis/requirements.md` (FR1 to FR6, NFR1 to NFR10). The personas are in `personas.md`. The plan answers are in `user-stories-questions.md`:

- **Q1**: two personas.
- **Q2**: the breakdown is by unit of work.
- **Q3**: every story is Must Have, which is the person's decision for version 1.
- **Q4**: averages round half up.
- **Q5**: a submission whose comment or product name contains an email address is rejected.

Groups 1 to 3 follow the build order: Unit 2, then Unit 3, then Unit 1. Groups 1 and 2 are checked through the APIs alone, so they can be tested before the UI exists. Group 4 is one end-to-end check across all three units.

## Decisions made in this stage

These refine the approved requirements. Each one names where it came from. Later stages build on D1 to D6 as written here.

- **D1. Rounding** [Q4]
  - Every average is rounded half up to one decimal, so 3.25 becomes 3.3 and 3.75 becomes 3.8.
  - The calculation uses exact decimal arithmetic, so binary floating point cannot turn 3.25 into 3.2.
  - A whole-number average is always shown with its decimal, as 4.0.
  - This refines FR3.1 and FR3.2.
- **D2. No email address in a comment or product name** [Q5; added to requirements.md as FR6.4 and referenced from FR1.2 and FR2.2]
  - **Rule and shared example list:** defined once, in requirements.md FR6.4. In short, an address is local characters, then `@`, then a domain made only of letters, digits, hyphens and dots, with at least one dot, ending in 2 or more letters; case is ignored. FR6.4 lists 5 Rejected and 4 Accepted examples [person, User Stories review R-12]. The form and the submission API apply the same rule, and their tests use that one list for both the comment and the product.
  - **Message:** "Please remove the email address from this field." It is attached to the field that contains the address: the comment, the product, or both.
  - **Limit of the rule:** it blocks address-shaped text when feedback is submitted. Text that is not shaped like an address, such as "ravi at example dot com", is accepted and shown as written.
- **D3. Final tie-break** [requirements.md A2]: when two feedbacks have the same `created_at`, the one saved later (the higher ID) is treated as newer. This applies to every "newest first" ordering.
- **D4. Request timeout** [person, User Stories review R-02]
  - Every call from the UI to the APIs gives up after 10 seconds. This covers the form submission and every dashboard request.
  - After the timeout the UI shows an error with a retry option.
  - The form keeps everything that was typed.
  - **Known limit** [person, User Stories review R-11; requirements.md A9]: if the first attempt reached the server but answered late, a retry saves the feedback a second time. This is accepted for version 1, and no double-save protection is added.
- **D5. Length is counted in Unicode code points** [person, User Stories review R-07]
  - The form, the submission API and the database all count the same way, so a simple emoji counts as 1.
  - MySQL uses `utf8mb4`.
  - This refines FR6.2.
- **D6. Strict input types** [User Stories review R-06, reviewer's suggested fix, no scope change]
  - Rating must be a JSON whole number: 4.0, `true` and `"4"` are rejected.
  - Product, email and comment must be JSON strings: a number, a list or `null` is rejected with a message for that field.
  - The request body must be valid JSON.
  - The same email may submit any number of times. Every valid submission is stored and counted, because there is no uniqueness rule (requirements.md A5).

## Group 1: Feedback Submission API (Unit 2)

### US1.1 Save a valid feedback

**As a** Feedback Giver, **I want** my product, email, comment and rating to be saved when they are valid, **so that** my feedback counts in the dashboard.

- **Priority:** Must Have
- **Traces:** FR2.1, FR2.3, FR2.4, FR2.5, FR6.1, NFR3, NFR8, D5, D6
- **Depends on:** none

**Acceptance criteria**

- **AC1.1.1**
  - Given the feedback table exists and is empty,
  - When a POST carries product "Phone X", a valid email, comment "Great battery" and rating 5,
  - Then the response is a success with the message "Feedback submitted",
  - And the table holds exactly one new row with those values and a `created_at` set by the server in UTC.
- **AC1.1.2**
  - Given a POST whose product is "  Phone   X  " and whose comment has leading and trailing spaces,
  - When it is saved,
  - Then the stored product is "Phone   X" (trimmed at the ends only), the stored comment is trimmed, and the stored product key is "phone x".
- **AC1.1.3**
  - Given the schema script has already created the table (`utf8mb4`) and rows exist,
  - When the schema script runs again,
  - Then it finishes without error and the existing rows are unchanged.
- **AC1.1.4**
  - Given a valid POST that also carries `id`, `created_at` or an unknown field,
  - When it is saved,
  - Then those extra values are ignored,
  - And the ID and `created_at` are set by the server.
- **AC1.1.5**
  - Given a valid POST whose comment is `x'); DROP TABLE feedback;--` and whose product is `O'Brien "Pro"`,
  - When it is saved and then read back through the analytics API,
  - Then both values are stored and returned exactly as sent,
  - And the table is intact.
- **AC1.1.6**
  - Given the same email has already submitted feedback for "Phone X",
  - When it submits another valid feedback for "Phone X",
  - Then the new feedback is saved too,
  - And both count toward the product's count and average.

**INVEST:** testable with the API alone, independent of the UI, small.

### US1.2 Reject missing, blank or wrongly typed fields

**As a** Feedback Giver, **I want** a clear message for every field I left out, left blank or filled with the wrong kind of value, **so that** I know exactly what to fix.

- **Priority:** Must Have
- **Traces:** FR2.2, NFR9, D6
- **Depends on:** none

**Acceptance criteria**

- **AC1.2.1**
  - Given a POST with no `email` field,
  - When it is sent,
  - Then the response is a 4xx naming `email` as required,
  - And no row is added.
- **AC1.2.2**
  - Given a POST whose comment is only spaces,
  - When it is sent,
  - Then the response is a 4xx saying the comment is required,
  - And no row is added.
- **AC1.2.3**
  - Given a POST missing both product and rating,
  - When it is sent,
  - Then a single 4xx response lists both fields, each with its own message.
- **AC1.2.4**
  - Given any rejected POST,
  - When the response arrives,
  - Then its JSON has the same shape as every other error response: a human-readable message, plus the field each message belongs to.
- **AC1.2.5**
  - Given a POST whose product is the number 123, whose email is `null`, or whose comment is a list,
  - When it is sent,
  - Then the response is a 4xx with a message for each of those fields,
  - And no row is added.
- **AC1.2.6**
  - Given a POST with an empty body, or a body that is not valid JSON,
  - When it is sent,
  - Then the response is a 4xx in the standard error shape,
  - And no row is added.

**INVEST:** independent of US1.1 (same endpoint, different input), testable.

### US1.3 Reject invalid values

**As a** Feedback Giver, **I want** values that break the rules to be refused with an explanation, **so that** only meaningful feedback is stored and the public dashboard stays clean.

- **Priority:** Must Have
- **Traces:** FR2.2, FR6.2, FR6.3, FR6.4, D2, D5, D6
- **Depends on:** none

**Acceptance criteria**

- **AC1.3.1**
  - Given a POST with rating 0, 6, 3.5, 4.0, `true`, the text "4", or `null`,
  - When it is sent,
  - Then the response is a 4xx saying the rating must be a whole number from 1 to 5,
  - And no row is added.
- **AC1.3.2**
  - Given a POST whose email is "bob@", "bob.example.com" or "a b@c.com",
  - When it is sent,
  - Then the response is a 4xx saying the email format is invalid.
- **AC1.3.3** (lengths counted in Unicode code points after trimming)
  - Given a product of 101 code points, a comment of 1001 code points, or an email of 255 code points,
  - When it is sent,
  - Then the response is a 4xx naming the field and its limit.
  - And a product of exactly 100 code points with a comment of exactly 1000 code points is accepted.
  - And a comment of exactly 1000 simple emoji (for example 😀) is accepted, while one of 1001 emoji is rejected.
- **AC1.3.4** (uses the shared example list in requirements.md FR6.4)
  - Given a comment or product that matches one of the five "Rejected" examples, including "ravi@my-site.com" and "ravi@site123.com",
  - When it is sent,
  - Then the response is a 4xx whose message "Please remove the email address from this field." is attached to that field,
  - And no row is added.
  - Given a comment and a product that both contain a "Rejected" example,
  - When it is sent,
  - Then the response carries the message for each of the two fields.
  - Given a comment or product that matches one of the four "Accepted" examples,
  - When it is sent with otherwise valid fields,
  - Then it is saved.
- **AC1.3.5**
  - Given a comment of 1000 emoji that was accepted,
  - When it is read back through the analytics API,
  - Then every emoji is returned intact.

**INVEST:** independent, testable, one rule per criterion.

### US1.4 Clear error when feedback cannot be saved

**As a** Feedback Giver, **I want** to be told when my feedback could not be saved, **so that** I can try again instead of assuming it went through.

- **Priority:** Must Have
- **Traces:** FR2.6, NFR9
- **Depends on:** none

**Acceptance criteria**

- **AC1.4.1**
  - Given the database cannot be reached,
  - When a valid POST is sent,
  - Then the response is a 5xx with the message "feedback could not be saved, try again later", in the standard error shape.
- **AC1.4.2**
  - Given a save fails part-way,
  - When the failure happens,
  - Then no partial row exists in the table.
- **AC1.4.3**
  - Given the database becomes reachable again,
  - When the same POST is sent,
  - Then it succeeds without restarting the API.

**INVEST:** testable by stopping the test database or pointing at a wrong port.

## Group 2: Feedback Analytics API (Unit 3)

### US2.1 See ratings per product

**As an** Insights Viewer, **I want** each product's feedback count and average rating, with spelling variants grouped together, **so that** I can compare products fairly.

- **Priority:** Must Have
- **Traces:** FR3.1, FR3.4, FR3.7, FR6.1, D1, D3
- **Depends on:** the feedback table from US1.1

**Acceptance criteria**

- **AC2.1.1**
  - Given these feedbacks, saved in this order:
    1. "Phone X" rated 5
    2. "PHONE X" rated 4
    3. "phone x" rated 4
    4. "phone  x " rated 2
  - When product-wise ratings are requested,
  - Then one entry is returned with count 4 and average 3.8,
  - And its display name is "phone  x", the trimmed spelling of the last one saved.
- **AC2.1.2**
  - Given ratings 3, 3, 3 and 4 for one product,
  - When product-wise ratings are requested,
  - Then its average is 3.3 (round half up),
  - And a product rated 4 and 4 shows an average of 4.0.
- **AC2.1.3**
  - Given product A with 3 feedbacks and products "beta" and "Alpha" with 2 each,
  - When product-wise ratings are requested,
  - Then the order is A first, then "Alpha", then "beta": highest count first, and equal counts by name A to Z, ignoring case.
- **AC2.1.4**
  - Given any data,
  - When product-wise ratings are requested,
  - Then no entry contains an email field.

**INVEST:** testable with the API alone after seeding the test database.

### US2.2 See the overall rating

**As an** Insights Viewer, **I want** one overall rating across all products, **so that** I know how the whole portfolio is received.

- **Priority:** Must Have
- **Traces:** FR3.2, D1
- **Depends on:** the feedback table from US1.1

**Acceptance criteria**

- **AC2.2.1**
  - Given product A has ratings 5, 5 and 5 and product B has rating 1,
  - When the overall rating is requested,
  - Then the result is 4.0 with a total count of 4.
  - This is the mean of all ratings, not the mean of the product averages, which would be 3.0.
- **AC2.2.2**
  - Given ratings 3, 3, 3 and 4,
  - When the overall rating is requested,
  - Then the result is 3.3.

**INVEST:** small, independent, testable.

### US2.3 See 10 feedbacks by filter

**As an** Insights Viewer, **I want** the 10 most recent, highest-rated or lowest-rated feedbacks, **so that** I can read what people are actually saying.

- **Priority:** Must Have
- **Traces:** FR3.3, FR3.4, FR3.6, NFR8, NFR9, D3
- **Depends on:** the feedback table from US1.1

**Acceptance criteria**

- **AC2.3.1**
  - Given 12 feedbacks,
  - When the `recent` filter is requested,
  - Then exactly the 10 newest are returned, newest first.
  - Each item has product (as submitted), rating, comment, and `created_at` in ISO 8601 UTC with a `Z` suffix. No item has an email field.
- **AC2.3.2**
  - Given two feedbacks rated 5, created at 10:00 and 11:00,
  - When the `high` filter is requested,
  - Then the 11:00 feedback comes first.
  - The `low` filter puts the lowest ratings first and orders ties newest first in the same way.
- **AC2.3.3**
  - Given two feedbacks with the same `created_at`,
  - When the `recent` filter is requested,
  - Then the one saved later (the higher ID) comes first.
- **AC2.3.4**
  - Given no filter value,
  - When the list is requested,
  - Then `recent` is used.
- **AC2.3.5**
  - Given the filter value "best",
  - When the list is requested,
  - Then the response is a 4xx in the standard error shape, and its message lists `recent`, `high` and `low`.

**INVEST:** testable with the API alone, independent of US2.1 and US2.2.

### US2.4 Get valid answers with no data, or when the database is down

**As an** Insights Viewer, **I want** the dashboard data to load correctly even when nothing has been submitted yet, **so that** a new install never looks broken.

- **Priority:** Must Have
- **Traces:** FR3.5, FR3.7, NFR9
- **Depends on:** the feedback table from US1.1

**Acceptance criteria**

- **AC2.4.1**
  - Given an empty table,
  - When product-wise ratings, the overall rating and each filter list are requested,
  - Then each returns a success status, with an empty product list, an overall rating of `null` with count 0, and an empty feedback list.
- **AC2.4.2**
  - Given the database cannot be reached,
  - When any analytics endpoint is called,
  - Then it returns a 5xx in the standard error shape, never a success with empty data.
- **AC2.4.3**
  - Given any analytics endpoint,
  - When a client sends POST, PUT, PATCH or DELETE to it,
  - Then the response is 405 Method Not Allowed, in the standard error shape (NFR9),
  - And no data changes.
  - An unknown path (404) on either API, and a GET on the submission endpoint (405), also answer in the standard error shape.

**INVEST:** small, testable.

## Group 3: Frontend UI (Unit 1)

### US3.1 Submit feedback from the form

**As a** Feedback Giver, **I want** to fill in one simple form and see "Feedback submitted", **so that** I know my feedback was received.

- **Priority:** Must Have
- **Traces:** FR1.1, FR1.3, FR1.5, FR5.2, D4
- **Depends on:** the submission API (US1.1)

**Acceptance criteria**

- **AC3.1.1**
  - Given the feedback page is open,
  - When I see the form,
  - Then it has fields for product (free text), email and comment, and a rating choice that offers only 1, 2, 3, 4 and 5.
- **AC3.1.2**
  - Given all four fields are valid,
  - When I submit,
  - Then "Feedback submitted" is shown and the form is cleared.
- **AC3.1.3**
  - Given a submission is in progress,
  - When I click submit again,
  - Then no second request is sent.
  - The submit button is enabled again as soon as the request finishes, or after 10 seconds at most.
- **AC3.1.4**
  - Given the page talks to the backend,
  - When any data is sent or read,
  - Then it goes only through the backend APIs, at the base URL set in the UI's own environment variable.

**INVEST:** testable with the API mocked (Vitest + React Testing Library).

### US3.2 Get validation messages before sending

**As a** Feedback Giver, **I want** to see beside each field what is wrong before anything is sent, **so that** I can fix it quickly.

- **Priority:** Must Have
- **Traces:** FR1.2, FR6.2, FR6.3, FR6.4, NFR7, D2, D5
- **Depends on:** none (client-side rules)

**Acceptance criteria**

- **AC3.2.1**
  - Given the comment holds only spaces,
  - When I submit,
  - Then a message beside the comment says it is required,
  - And no request is sent,
  - And the other fields keep their values.
- **AC3.2.2**
  - Given no rating is selected, or the email is "bob@",
  - When I submit,
  - Then each invalid field shows its own message.
- **AC3.2.3** (uses the shared example list in requirements.md FR6.4)
  - Given the comment or product matches one of the five "Rejected" examples, including "ravi@my-site.com" and "ravi@site123.com",
  - When I submit,
  - Then "Please remove the email address from this field." is shown beside that field,
  - And no request is sent.
  - Given both the comment and the product contain a "Rejected" example,
  - When I submit,
  - Then the message is shown beside each of the two fields.
  - Given the comment or product matches one of the four "Accepted" examples,
  - When I submit,
  - Then no email message is shown for it.
- **AC3.2.4**
  - Given I use only the keyboard and a screen reader,
  - When I fill in the form,
  - Then every field has a visible label, I can choose a rating with the keyboard, and each message is announced with its field.
  - Every error and success message shows text or an icon, so it is never shown by colour alone.
- **AC3.2.5**
  - Given a product of 101 code points, or a comment of 1001 simple emoji,
  - When I submit,
  - Then the message names the limit,
  - And a comment of exactly 1000 emoji passes the form check, counted the same way as the API (D5).

**INVEST:** testable without any API.

### US3.3 Keep my input when submission fails

**As a** Feedback Giver, **I want** everything I typed to stay in the form when submission fails, **so that** I do not have to retype it.

- **Priority:** Must Have
- **Traces:** FR1.4, FR6.4, NFR9, D2, D4
- **Depends on:** the submission API error shape (US1.2, US1.4)

**Acceptance criteria**

- **AC3.3.1**
  - Given the submission API is not running,
  - When I submit a valid form,
  - Then a message says the feedback could not be submitted and offers to try again,
  - And all four fields keep their values.
- **AC3.3.2**
  - Given the API rejects the email,
  - When the response arrives,
  - Then the API's message is shown beside the email field,
  - And the form keeps its values.
- **AC3.3.3**
  - Given the API returns a 5xx,
  - When the response arrives,
  - Then a general error message with a retry option is shown, never a success message,
  - And the form keeps its values.
- **AC3.3.4**
  - Given the API rejects the comment with "Please remove the email address from this field.",
  - When the response arrives,
  - Then that message is shown beside the comment field,
  - And the form keeps its values.
- **AC3.3.5**
  - Given the submission API does not answer,
  - When 10 seconds have passed,
  - Then an error with a retry option is shown, the submit button is enabled, and all four fields keep their values.

**INVEST:** testable with the API mocked.

### US3.4 See product ratings and the overall rating on the dashboard

**As an** Insights Viewer, **I want** a table of products with their counts and averages, plus the overall rating, **so that** I see the big picture at a glance.

- **Priority:** Must Have
- **Traces:** FR4.1, FR4.2, FR4.5, NFR3, D1
- **Depends on:** the analytics API (US2.1, US2.2)

**Acceptance criteria**

- **AC3.4.1**
  - Given the API returns three products,
  - When the analytics page opens,
  - Then a table shows each product's name, feedback count and average, in the order the API returned them.
- **AC3.4.2**
  - Given an overall rating of 4.0 from 4 feedbacks,
  - When the page shows it,
  - Then it reads 4.0 (not 4), together with the total count 4.
- **AC3.4.3**
  - Given a mocked analytics response whose feedback item also carries an `email` value of "hidden@example.com" (more than the contract sends),
  - When the page is shown,
  - Then "hidden@example.com" appears nowhere on the page.
  - The page reads no email field. The real analytics API sends none (AC2.1.4, AC2.3.1).
- **AC3.4.4**
  - Given a product named `<b>Phone</b><script>alert(1)</script>`,
  - When it appears in the product table,
  - Then the text is shown literally and no script runs.

**INVEST:** testable with the API mocked.

### US3.5 Read 10 feedbacks and switch the filter

**As an** Insights Viewer, **I want** to switch between the Recent, High and Low feedback lists, **so that** I can read the latest, the best and the worst comments.

- **Priority:** Must Have
- **Traces:** FR4.3, FR4.6, NFR3, NFR8
- **Depends on:** the analytics API (US2.3)

**Acceptance criteria**

- **AC3.5.1**
  - Given the analytics page opens,
  - When the list loads,
  - Then Recent is selected, and up to 10 entries show product, rating, comment and the date submitted, in my local time zone.
- **AC3.5.2**
  - Given I pick Low,
  - When the list reloads,
  - Then it shows the API's Low list, lowest rating first.
- **AC3.5.3**
  - Given I switch quickly from Recent to High to Low,
  - When the responses arrive out of order,
  - Then only the Low result is shown.
- **AC3.5.4**
  - Given a comment or product containing `<script>alert(1)</script>`,
  - When it is listed,
  - Then the text is shown literally and no script runs.

**INVEST:** testable with the API mocked.

### US3.6 Understand loading, empty and error states

**As an** Insights Viewer, **I want** the dashboard to say clearly when it is loading, when there is no feedback yet, and when something failed, **so that** I never mistake a problem for "no data".

- **Priority:** Must Have
- **Traces:** FR4.4, D4
- **Depends on:** the analytics API (US2.4)

**Acceptance criteria**

- **AC3.6.1**
  - Given the API returns empty results,
  - When the page opens,
  - Then it shows "No feedback yet", an empty product table, and "–" as the overall rating, never 0.
- **AC3.6.2**
  - Given the analytics API is not running,
  - When the page opens,
  - Then an error message says the data could not be loaded and offers a way to try again.
- **AC3.6.3**
  - Given the dashboard has three sections (the product table, the overall rating and the feedback list),
  - When exactly one of their requests fails while the others succeed,
  - Then the sections that loaded stay visible,
  - And the failed section shows its own error with a retry.
  - This holds for each of the three sections.
- **AC3.6.4**
  - Given a dashboard request is still pending,
  - When the page is shown,
  - Then a loading indicator is visible.
  - After 10 seconds without an answer, the request gives up and that section shows its error with a retry.

**INVEST:** testable with the API mocked.

### US3.7 Move between the form and the dashboard without logging in

**As a** Feedback Giver or Insights Viewer, **I want** to reach either page directly and switch between them, **so that** I can give feedback and see results without an account.

- **Priority:** Must Have
- **Traces:** FR5.1
- **Depends on:** none

**Acceptance criteria**

- **AC3.7.1**
  - Given no login exists,
  - When I open the feedback page or the analytics page by its URL,
  - Then it loads directly.
- **AC3.7.2**
  - Given I am on either page,
  - When I use the link to the other page,
  - Then that page opens.

**INVEST:** small, testable.

## Group 4: End-to-end check (all units)

### US4.1 See my submitted feedback on the dashboard

**As a** Feedback Giver and Insights Viewer, **I want** feedback I submit in the form to appear on the dashboard, **so that** I know the whole application works together, not just each part on its own.

- **Priority:** Must Have
- **Traces:** FR1.3, FR4.3, FR5.2, NFR2 (the real browser call crosses origins, so CORS is checked here)
- **Depends on:** US1.1, US2.3, US3.1, US3.5. This story is checked once all three units are built.
- **Where it runs:** Build and Test, with the submission API, the analytics API and the React app all running against the MySQL test database. It is a manual check: a person follows steps written in the README, so anyone can repeat it. No browser automation tool is added; one would only be added if the person asks for it [User Stories review R-16].

**Acceptance criteria**

- **AC4.1.1**
  - Given all three units are running and the test database is empty,
  - When I open the feedback page in a browser and submit product "Phone X", a valid email, comment "End-to-end check" and rating 4,
  - Then "Feedback submitted" is shown.
- **AC4.1.2**
  - Given that submission,
  - When I open the analytics page with Recent selected,
  - Then the first entry shows product "Phone X", rating 4 and comment "End-to-end check", with no email.
  - The product table shows "Phone X" with count 1 and average 4.0.
- **AC4.1.3**
  - Given the browser calls the APIs from the React app's origin,
  - When those calls are made,
  - Then the calls succeed and the browser reports no CORS error.

**INVEST:** one observable outcome across units. It depends on the other groups by design, and it is the only story that does.

## Coverage of non-functional requirements

Some NFRs are not user-visible behaviour, so later stages carry them:

- **NFR Requirements:**
  - NFR1 (secrets in `.env`);
  - NFR2 (CORS from configured origins; also exercised end to end in AC4.1.3);
  - NFR6 (responsiveness at local scale);
  - NFR10 (code quality checks).
- **Code Generation:** NFR5 (README local run steps).
- **Build and Test:** NFR4 (automated tests per unit).

These NFRs are covered by stories:

- **NFR3** (parameterized database access and plain-text display): AC1.1.5 (SQL-looking and quoted values stored and returned literally), AC3.4.4 (product name shown as text) and AC3.5.4 (comment or product shown as text).
- **NFR7** (accessibility, including "not by colour alone"): AC3.2.4.
- **NFR8** (time handling): AC2.3.1 and AC3.5.1.
- **NFR9** (standard error shape): AC1.2.4, AC1.2.6, AC1.4.1, AC2.3.5, AC2.4.2, AC2.4.3 and AC3.3.2.

## Dependencies

- **Group 1 (US1.1 to US1.4):** no dependencies. It is built first, as Unit 2.
- **Group 2 (US2.1 to US2.4):** depends on the feedback table from US1.1. It is built second, as Unit 3.
- **Group 3 (US3.1 to US3.7):** depends on the API contracts from Groups 1 and 2, which Contract Design settles. It is built third, as Unit 1. Its stories are tested with the APIs mocked, so each stays independently testable.
- **Group 4 (US4.1):** depends on all three units. It is checked in Build and Test.
