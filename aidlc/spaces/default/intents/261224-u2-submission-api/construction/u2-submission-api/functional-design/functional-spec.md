# Functional Specification: u2-submission-api (Feedback Submission API)

**Unit:** U2, `u2-submission-api`, kind `service` (`inception/units-generation/unit-of-work.md`).
**Component built:** FeedbackSubmission (`inception/domain-design/components.md`).
**Stories implemented** (from `inception/user-stories/stories.md`, as assigned in `inception/units-generation/unit-of-work-story-map.md`):
- US1.1 Save a valid feedback (every criterion; U3 adds the read-back half of AC1.1.5);
- US1.2 Reject missing, blank or wrongly typed fields;
- US1.3 Reject invalid values (every criterion; U3 adds the read-back half of AC1.3.5);
- US1.4 Clear error when feedback cannot be saved;
- US2.4, the part of AC2.4.3 the submission app answers: 404 on an unknown path and 405 on a non-POST method;
- US4.1, this unit's README section and the CORS settings AC4.1.3 relies on. AC4.1.1 to AC4.1.3 themselves are owned by U1.

**Requirements covered:** FR2.1 to FR2.6, FR6.1 to FR6.4, NFR1, NFR2, NFR3, NFR8 and NFR9 from `inception/requirements-analysis/requirements.md`, under the contracts C1, C3, C4 and C5 in `inception/contract-design/contract-summary.md`.
**Decisions taken in this stage** (`functional-design-questions.md`): only English letters count in the two email rules (Q1 = A); the email shape is the email-in-text shape applied to the whole value (Q2 = A); the product key gets no Unicode normalization (Q3 = B); only `application/json` bodies are read (Q4 = A).

This file is the source of truth for the unit's workflows and state transitions. `entities.md` is the source of truth for data shapes and `rules.md` for decisions; the diagram and rules summary below are derived from them.

## Workflows

### W1. Submit one feedback (`POST /api/feedback`)

Actor: any browser page on a configured origin (in practice U1's ApiClient), or a test client. No login.

1. The request arrives. If it carries an `Origin` header, the CORS rule (BR6.3) decides whether the answer will carry the allow headers; this does not stop the request from being handled.
2. Route check (BR1.5): any path other than exactly `/api/feedback` answers 404; any method other than POST on that path answers 405. Both use the standard error shape (BR5.5) and end here.
3. Content type check (BR1.1): anything but `application/json` answers 422 "The request body must be a JSON object." and ends here.
4. Body check (BR1.2): an empty body, invalid JSON, or JSON that is not an object answers the same 422 and ends here. A repeated key keeps its last value (BR1.4).
5. Keep only `product`, `email`, `comment` and `rating`; every other field is dropped (BR1.3).
6. Trim `product`, `email` and `comment` when they are text (BR2.1).
7. Check all four fields, each independently, stopping at the first rule each field fails (BR3.8):
   - product: BR2.2, BR3.1, BR3.2;
   - email: BR2.2, BR3.3, BR3.4;
   - comment: BR2.2, BR3.5, BR3.6;
   - rating: BR2.3.
8. If any field failed, answer 422 with one `errors` entry per failed field and the field messages in `rules.md`, and end here. Nothing touches the database.
9. Build the product key from the trimmed product (BR4.1).
10. Open a database connection, giving up after 5 seconds (BR5.1). If a connection cannot be opened for any reason (refused, unreachable, timed out, wrong credentials, unknown database, too many connections), answer 503 "Feedback could not be saved, try again later." and end here.
11. Take the current UTC time for `created_at`, once, now that the connection is open and just before the insert (BR4.3).
12. Write one row with product, product key, email, comment, rating and created_at, all as bound parameters, in one atomic write limited to 3 seconds (BR4.4). The database assigns the id.
13. If the connection is lost or the insert runs past 3 seconds, answer 503; for every other database error (for example a missing table) or unexpected error, answer 500 with the same message (BR5.2). No partial row ever remains. After a lost connection or a timed-out insert the feedback may or may not have been saved (requirements A9). The log records the real cause as the error type and the MySQL error code (never the database's message text), never a password or the submitted email, product or comment (BR5.3).
14. Answer 201 `{"message": "Feedback submitted"}` (BR4.5).

The next request starts again at step 1 with its own database attempt, so a database that comes back is used at once (BR5.4).

```mermaid
flowchart TD
  A[Request arrives] --> B{"Path and method: POST /api/feedback?"}
  B -- "unknown path" --> E404["404 standard error"]
  B -- "other method" --> E405["405 standard error"]
  B -- "yes" --> C{"Content-Type application/json?"}
  C -- "no" --> E422B["422 body must be a JSON object"]
  C -- "yes" --> D{"Body is one JSON object?"}
  D -- "no" --> E422B
  D -- "yes" --> F["Drop unknown fields, trim text fields"]
  F --> G{"All four fields pass?"}
  G -- "no" --> E422F["422 one entry per failed field"]
  G -- "yes" --> H["Build product key"]
  H --> I{"Connection opens within 5 s?"}
  I -- "no" --> E503["503 could not be saved"]
  I -- "yes" --> T["Take UTC time for created_at"]
  T --> J{"One-row write completes within 3 s?"}
  J -- "connection lost or timed out" --> E503
  J -- "other failure" --> E500["500 could not be saved"]
  J -- "yes" --> OK["201 Feedback submitted"]
```

<!-- Text fallback: a request is first routed (unknown path 404, other method 405). A POST to /api/feedback must declare application/json and carry one JSON object, otherwise 422 with the body message. Unknown fields are dropped and text fields trimmed. If any of the four fields fails, 422 lists each failed field. Otherwise the product key is built and a connection is opened within 5 seconds (else 503). The UTC time is then taken and one row is written within 3 seconds: a lost connection or timeout gives 503, any other failure 500, and success gives 201 "Feedback submitted". -->

### W2. Create the table (the create-schema command)

Actor: a developer following the README, once per database (development) and by the test setup (test).

1. Read the database settings from the unit's own settings (BR6.2). A missing setting stops the command with an error naming it.
2. Reach the database within 5 seconds; otherwise stop with a clear error and a failure exit status.
3. Run `shared/schema.sql`, which creates the `feedback` table only when it does not exist (BR6.1).
4. Report success. A second run does the same and changes nothing, so existing rows stay (AC1.1.3).

The command never drops or alters a table. A table that exists with different columns is left as it is; the README tells the developer to drop and recreate the development table in that case. The test table never needs this, because each test run recreates it (W4).

### W3. Start the app

1. Read the settings (BR6.2): database connection details and the allowed frontend origins. A missing setting stops the start with an error naming it.
2. Start serving without contacting the database. The app does not need the database to start; a database that is down only affects W1 steps 10 to 12.

### W4. Run the unit's tests

1. Read the test database settings (BR6.2).
2. Guard (BR6.4): if the test database name does not end in `_test`, or names the same database as the main settings, stop before touching any database.
3. Only after the guard passes, drop the test table and recreate it from `shared/schema.sql` at the start of the run, so a change to the schema file always reaches the tests. Empty it before each test that counts rows.
4. Run the checks of W1 against the test table, including every example in the four files of `shared/examples/` (contract C4), loaded by name. `shared/examples/README.md` is the single table of how each file is checked: the fields it applies to, the rule it checks, and the exact message for a rejected example. U2's and U1's tests both follow it:

| File | Fields (an example with no `field`) | Rule checked | Message for `reject` |
|------|-------------------------------------|--------------|----------------------|
| `email-in-text.json` | product and comment, each checked | BR3.2, BR3.6 (detection BR3.7) | Please remove the email address from this field. |
| `length.json` | `field` is always given | BR3.1, BR3.4, BR3.5 | the field's length message ("Product must be 100 characters or fewer.", "Email must be 254 characters or fewer.", "Comment must be 1000 characters or fewer.") |
| `trimming.json` | product and comment, each checked (an email example gives `field: email`) | BR2.1, BR2.2 | the field's required message ("Product is required.", "Email is required.", "Comment is required.") |
| `email-format.json` | email | BR3.3 | Enter an email address like name@example.com. |

   `accept` means the whole field passes every one of its rules, so each accepted input is fully valid for every field it applies to (an accepted email in `length.json` is also address-shaped). `reject` means the field fails with exactly the listed message, because it passes the rules before the one under test.

### W5. Answer a CORS preflight

1. A browser sends `OPTIONS /api/feedback` with an `Origin` and the requested method and headers.
2. If the origin is configured, answer with the allow headers for POST and OPTIONS and the `Content-Type` header (BR6.3). Otherwise answer without allow headers.
3. The preflight answer is exempt from the 405 rule and the standard error shape.

## State transitions

Feedback has no lifecycle after it is saved: it is created once and never edited or deleted (requirements A6). The only state machine is the handling of one submission:

```mermaid
stateDiagram-v2
  [*] --> Received
  Received --> Refused: route, content type or body fails
  Received --> Checked: body is one JSON object
  Checked --> Refused: any field fails
  Checked --> Saving: all four fields pass
  Saving --> Saved: one row written
  Saving --> Failed: database unreachable or write fails
  Refused --> [*]
  Saved --> [*]
  Failed --> [*]
```

<!-- Text fallback: a submission is Received; it is Refused when the route, content type or body fails, otherwise Checked. A Checked submission is Refused when any field fails, otherwise Saving. Saving ends Saved when one row is written, or Failed when the database is unreachable or the write fails. Refused, Saved and Failed are final. -->

| State | Answer | Row in the table |
|-------|--------|------------------|
| Refused | 404, 405 or 422 | none |
| Saved | 201 | exactly one |
| Failed | 503 or 500 | never a partial row; after a lost connection or timed-out insert, the row may or may not exist (A9) |

## Business scenarios

| # | Given | Then | Rules |
|---|-------|------|-------|
| S1 | product "Phone X", a valid email, comment "Great battery", rating 5 | 201; one row with those values and a UTC created_at | BR4.2 to BR4.5 |
| S2 | product "  Phone   X  ", comment with edge spaces | stored product "Phone   X", comment trimmed, key "phone x" | BR2.1, BR4.1, BR4.2 |
| S3 | body also carries id, created_at and "foo" | ignored; server sets id and created_at | BR1.3, BR4.3 |
| S4 | comment `x'); DROP TABLE feedback;--`, product `O'Brien "Pro"` | both stored exactly; table intact | BR4.2, BR4.4 |
| S5 | the same email submits "Phone X" twice | two rows | BR4.4 |
| S6 | no email field | 422, email "Email is required." | BR2.2, BR3.8 |
| S7 | product and rating missing | one 422 with two entries | BR2.2, BR2.3, BR3.8 |
| S8 | product 123, email null, comment a list | 422 with three required messages | BR2.2 |
| S9 | empty body, invalid JSON, a JSON list, or `text/plain` | 422 body message, errors empty | BR1.1, BR1.2 |
| S10 | rating 0, 6, 3.5, 4.0, true, "4" or null | 422 "Choose a rating from 1 to 5." | BR2.3 |
| S11 | email "bob@", "a@b@c.com" or "o'brien@example.com" | 422 email format message | BR3.3 |
| S12 | product of 101 code points; comment of 1001 emoji; email of 255 | 422 naming each limit | BR3.1, BR3.4, BR3.5 |
| S13 | product of 100 and comment of 1000 emoji | 201 | BR3.1, BR3.5 |
| S14 | comment "contact me at ravi@example.com" and product "ravi@site123.com" | 422 with both fields' email-in-text message | BR3.2, BR3.6, BR3.7 |
| S15 | comment "ravi at example dot com" or "josé@exemplo.com" | 201 | BR3.7 |
| S15a | comment "mail ravi@example.com." or "ravi@example.com,thanks" | 422 email-in-text message | BR3.7 |
| S16 | database stopped | 503 "Feedback could not be saved, try again later."; no row (the connection never opened) | BR5.1 |
| S17 | database started again | the same POST gives 201 without restarting | BR5.4 |
| S18 | GET /api/feedback; POST /api/feedbacks | 405; 404, both in the standard shape | BR1.5, BR5.5 |
| S19 | the create-schema command run twice | no error; rows unchanged | BR6.1 |
| S20 | a 500 answer to a configured origin | carries the CORS allow headers | BR6.3 |

## Integration points

- **U1 (ApiClient):** calls W1 through contract C1 and reads every error through C5. U1 relies on the status first (201 success; 422 with field entries; any 5xx), so the status codes above are part of the contract and cannot change without the person's approval.
- **U3:** shares only the `feedback` table and `shared/schema.sql` (contract C3). U3 groups by the stored `product_key`, so BR4.1 decides U3's groups; this unit never reads analytics.
- **U1 tests:** read `shared/examples/` (contract C4). The examples added for Q1 and Q2 bind U1's browser checks to the same answers.

## Entity relationship view (derived from entities.md)

```mermaid
erDiagram
  FEEDBACK {
    id_number id PK
    text product
    text product_key
    text email
    text comment
    whole_number rating
    utc_instant created_at
  }
```

<!-- Text fallback: one stored entity, FEEDBACK, with id (primary key), product, product_key, email, comment, rating and created_at. It has no relationships. -->

## Rules summary (derived from rules.md)

- **Request:** JSON only (BR1.1), one object (BR1.2), unknown fields ignored (BR1.3), last repeated key wins (BR1.4), only POST on `/api/feedback` (BR1.5).
- **Fields:** trimmed first (BR2.1); required and typed (BR2.2, BR2.3); product length and email-in-text (BR3.1, BR3.2); email shape and length (BR3.3, BR3.4); comment length and email-in-text (BR3.5, BR3.6); address detection with English letters only (BR3.7); every failed field reported once (BR3.8).
- **Saving:** key without normalization (BR4.1), text stored as trimmed (BR4.2), server-set id and time taken just before the insert (BR4.3), never a partial row, bound parameters, 3-second insert limit (BR4.4), 201 (BR4.5).
- **Failures:** 503 when a connection cannot be opened, is lost or times out (BR5.1), 500 for every other error (BR5.2), real cause logged without secrets or feedback content (BR5.3), recovery without restart (BR5.4), standard shape always (BR5.5).
- **Setup:** idempotent create-schema (BR6.1), settings only from uncommitted settings (BR6.2), CORS for configured origins only (BR6.3), tests only on a `_test` database, with the test table recreated each run (BR6.4).
