# Business Rules: u2-submission-api (Feedback Submission API)

**Inputs:**
- `inception/requirements-analysis/requirements.md` (FR2.1 to FR2.6, FR6.1 to FR6.4, NFR1 to NFR3, NFR8, NFR9);
- `inception/user-stories/stories.md` (US1.1 to US1.4, US2.4, US4.1; D2, D5, D6);
- `inception/domain-design/components.md` (FeedbackSubmission behaviour, the table, the shared example files);
- `inception/units-generation/unit-of-work.md` (U2 responsibilities, test database guard);
- `inception/contract-design/contract-summary.md` (C1 field messages and rule order, C3, C4, C5 status codes, the whitespace rule, the 5-second database connect timeout);
- the answers in `functional-design-questions.md`: Q1 = A (English letters only), Q2 = A (email shape = the email-in-text shape), Q3 = B (no Unicode normalization of the product key), Q4 = A (only `application/json`).

Rules are grouped in the order a request meets them. Within group BR3 the order of the rules for one field is the contract's rule order: a field gets the message of the first rule it fails, and no other.

```yaml
rules:
  # BR1: the request itself
  - id: BR1.1
    statement: A submission must declare its body as JSON.
    category: validation
    applies_to: the POST request
    trigger: every POST to the submission endpoint
    logic: >
      IF the Content-Type is not application/json (a charset parameter such as
      "; charset=utf-8" is allowed, and the media type is matched ignoring case)
      THEN refuse the request before reading the body.
    violation: 422, message "The request body must be a JSON object.", errors empty; nothing saved
    source: FR2.1, NFR9 (Q4 = A)

  - id: BR1.2
    statement: The body must be one JSON object.
    category: validation
    applies_to: the POST body
    trigger: every POST that passes BR1.1
    logic: >
      IF the body is empty, is not valid JSON, or is valid JSON that is not an object
      (a list, a string, a number, true, false or null)
      THEN refuse the request without checking any field.
    violation: 422, message "The request body must be a JSON object.", errors empty; nothing saved
    source: FR2.2, NFR9

  - id: BR1.3
    statement: Only product, email, comment and rating are read from the body.
    category: policy
    applies_to: FeedbackSubmission
    trigger: a body that passes BR1.2
    logic: >
      IF the body carries any other field, including id or created_at,
      THEN ignore it; it is neither checked nor stored, and it never causes an error.
    violation: none (silently ignored)
    source: FR2.1

  - id: BR1.4
    statement: When the body names the same field twice, the last value counts.
    category: policy
    applies_to: FeedbackSubmission
    trigger: a body with a repeated key
    logic: IF a key appears more than once THEN use its last value, as standard JSON readers do.
    violation: none
    source: FR2.1 (corner settled without a question in functional-design-questions.md)

  - id: BR1.5
    statement: The app answers only POST on /api/feedback.
    category: validation
    applies_to: every request to the submission app
    trigger: any request
    logic: >
      IF the path is /api/feedback and the method is not POST (and the request is not a CORS
      preflight, see BR6.3) THEN answer 405.
      IF the path is anything else, including /api/feedback/ with a trailing slash,
      THEN answer 404; the app never redirects.
    violation: 405 or 404 in the standard error shape, errors empty; nothing saved
    source: FR2.1, NFR9

  # BR2: trimming, presence and type
  - id: BR2.1
    statement: Product, email and comment are trimmed before every other check.
    category: calculation
    applies_to: product, email, comment
    trigger: a body that passes BR1.2, for each of the three fields that holds text
    logic: >
      Remove, from both ends only, every character in the set Unicode White_Space plus U+FEFF.
      Characters inside the value are kept as they are. Lengths, blank checks, the email
      checks and the stored value all use the trimmed value.
    violation: none (a transformation)
    source: FR2.4, FR6.2

  - id: BR2.2
    statement: Product, email and comment must be present, must be text, and must not be blank.
    category: validation
    applies_to: product, email, comment
    trigger: a body that passes BR1.2
    logic: >
      IF the field is missing, is null, is not a JSON string (a number, a list, an object,
      true or false), or is empty after BR2.1
      THEN the field fails with its required message.
    violation: 422 with the field's entry "Product is required." / "Email is required." / "Comment is required."; nothing saved
    source: FR2.2, D6

  - id: BR2.3
    statement: Rating must be a JSON whole number from 1 to 5.
    category: validation
    applies_to: rating
    trigger: a body that passes BR1.2
    logic: >
      IF rating is missing, null, true or false, text (including "4"), a number written with a
      fraction or exponent (3.5, 4.0, 4e0), or a whole number outside 1 to 5
      THEN rating fails. Only the JSON integers 1, 2, 3, 4 and 5 pass.
    violation: 422 with the entry "Choose a rating from 1 to 5."; nothing saved
    source: FR2.2, D6

  # BR3: field values, in the contract's rule order
  - id: BR3.1
    statement: Product is at most 100 code points.
    category: validation
    applies_to: product
    trigger: product passed BR2.2
    logic: IF the trimmed product has more than 100 Unicode code points THEN it fails.
    violation: 422 with "Product must be 100 characters or fewer."; nothing saved
    source: FR6.2, D5

  - id: BR3.2
    statement: Product must not contain an email address.
    category: validation
    applies_to: product
    trigger: product passed BR3.1
    logic: IF the trimmed product contains an email address as defined in BR3.7 THEN it fails.
    violation: 422 with "Please remove the email address from this field."; nothing saved
    source: FR6.4, D2

  - id: BR3.3
    statement: Email must have the shape of an email address.
    category: validation
    applies_to: email
    trigger: email passed BR2.2
    logic: >
      "English letters" means exactly the ranges A to Z and a to z, matched as those two ranges
      with no Unicode case folding: characters such as the long s (U+017F), the Kelvin sign
      (U+212A), dotted capital I (U+0130) and dotless i (U+0131) are never letters here.
      The whole trimmed value must be, with nothing before or after:
      one or more English letters, digits, or the characters . _ % + - ;
      then exactly one @;
      then a domain made only of English letters, digits, hyphens and dots, containing at
      least one dot, whose part after the last dot is 2 or more English letters.
      IF the value does not have this shape THEN it fails.
      So "bob@", "bob.example.com", "a b@c.com", "ravi@example", "a@b@c.com",
      "o'brien@example.com", "ravi@example.c0m" and "josé@exemplo.com" fail.
      No DNS or mailbox check is made.
    violation: 422 with "Enter an email address like name@example.com."; nothing saved
    source: FR6.3 (Q1 = A, Q2 = A)

  - id: BR3.4
    statement: Email is at most 254 code points.
    category: validation
    applies_to: email
    trigger: email passed BR3.3
    logic: IF the trimmed email has more than 254 Unicode code points THEN it fails.
    violation: 422 with "Email must be 254 characters or fewer."; nothing saved
    source: FR6.2, D5

  - id: BR3.5
    statement: Comment is at most 1000 code points.
    category: validation
    applies_to: comment
    trigger: comment passed BR2.2
    logic: >
      IF the trimmed comment has more than 1000 Unicode code points THEN it fails.
      A simple emoji is one code point, so 1000 emoji pass and 1001 fail.
    violation: 422 with "Comment must be 1000 characters or fewer."; nothing saved
    source: FR6.2, D5

  - id: BR3.6
    statement: Comment must not contain an email address.
    category: validation
    applies_to: comment
    trigger: comment passed BR3.5
    logic: IF the trimmed comment contains an email address as defined in BR3.7 THEN it fails.
    violation: 422 with "Please remove the email address from this field."; nothing saved
    source: FR6.4, D2

  - id: BR3.7
    statement: Text contains an email address when an address-shaped run appears anywhere in it.
    category: validation
    applies_to: product and comment (used by BR3.2 and BR3.6)
    trigger: BR3.2 or BR3.6
    logic: >
      The text contains an email address IF any part of it, with no spaces in between, is:
      one or more English letters, digits or . _ % + - characters; then @; then a domain of
      English letters, digits, hyphens and dots with at least one dot, whose part after the
      last dot is 2 or more English letters. "English letters" means exactly A to Z and a to z,
      with no Unicode case folding (as in BR3.3). The match is not anchored: whatever comes
      before or after the matching part (letters, digits, punctuation, brackets) does not
      matter, so "ravi@example.com1" and "ravi@example.com,thanks" are rejected.
      Rejected: "contact me at ravi@example.com", "RAVI@EXAMPLE.CO.IN",
      "(ravi.k+test@example.com)", "ravi@my-site.com", "ravi@site123.com",
      "mail ravi@example.com." and "ravi@example.com,thanks".
      Accepted: "meet @ 5pm", "follow @brand", "ravi@localhost", "ravi at example dot com",
      and "josé@exemplo.com" (the character before @ is not an English letter, Q1 = A).
    violation: see BR3.2 and BR3.6
    source: FR6.4, D2 (Q1 = A)

  - id: BR3.8
    statement: Every invalid field is reported in one answer, once each.
    category: policy
    applies_to: the 422 answer for field errors
    trigger: one or more fields failed in BR2 or BR3
    logic: >
      Check all four fields. Each field that fails gets exactly one errors entry, for the first
      rule it fails in the order BR2.2 or BR2.3, then BR3.1 to BR3.6 for that field. Fields that
      pass get no entry. IF at least one field failed THEN answer 422 with message
      "Some fields need fixing." and save nothing.
    violation: 422 in the standard error shape; nothing saved
    source: FR2.2, NFR9

  # BR4: saving
  - id: BR4.1
    statement: The product key is the trimmed product with inner spaces collapsed, in lower case.
    category: calculation
    applies_to: Feedback.product_key
    trigger: a submission that passed every BR2 and BR3 rule
    logic: >
      Take the trimmed product (BR2.1); replace every run of one or more characters from the
      BR2.1 whitespace set with a single space (U+0020); lowercase the result using full Unicode
      lowercasing. No Unicode normalization is applied (Q3 = B), so text that looks the same but
      is built from different characters gives different keys. "  Phone   X  " gives "phone x".
    violation: none (a transformation)
    source: FR6.1 (Q3 = B)

  - id: BR4.2
    statement: Stored text is the trimmed value, otherwise exactly as sent.
    category: policy
    applies_to: Feedback.product, Feedback.email, Feedback.comment
    trigger: saving a valid submission
    logic: >
      Store each text field after BR2.1 trimming and nothing else: no case change, no
      normalization, no escaping, no removal of line breaks, quotes, SQL-looking text or emoji.
    violation: none
    source: FR2.3, FR2.4, NFR3

  - id: BR4.3
    statement: The server sets id and created_at.
    category: policy
    applies_to: Feedback.id, Feedback.created_at
    trigger: saving a valid submission
    logic: >
      id is generated by the database when the row is written. created_at is the server's
      current time in UTC, to the microsecond, taken once, after the database connection is
      open and just before the insert. Values for either sent by the client are ignored (BR1.3).
    violation: none
    source: FR2.3, NFR8

  - id: BR4.4
    statement: A valid submission writes exactly one whole row, or nothing.
    category: constraint
    applies_to: Feedback
    trigger: a submission that passed every BR2 and BR3 rule
    logic: >
      Write one row in a single atomic write, passing every value as a bound parameter and never
      by building statement text from it. The insert is limited to 3 seconds, so connecting
      (up to 5 seconds, BR5.1) plus saving stays under the UI's 10-second timeout. IF the write
      does not complete THEN no partial row ever remains. After a lost connection or an insert
      that ran out of time, the feedback may or may not have been saved (requirements A9 accepts
      that a retry can then save it twice). There is no uniqueness check: the same email, product and comment may be
      saved any number of times, and each is counted.
    violation: see BR5.1 and BR5.2
    source: FR2.3, FR2.6, NFR3

  - id: BR4.5
    statement: A saved feedback is answered with 201 "Feedback submitted".
    category: policy
    applies_to: the success answer
    trigger: BR4.4 completed
    logic: Answer 201 with the body message "Feedback submitted" and nothing about the stored row.
    violation: none
    source: FR2.3

  # BR5: failures
  - id: BR5.1
    statement: When a database connection cannot be opened, is lost, or times out, the answer is 503.
    category: policy
    applies_to: the save path
    trigger: a valid submission whose database connection fails
    logic: >
      IF a connection cannot be opened for any reason (refused, host unreachable, no answer
      within 5 seconds, wrong user or password, unknown database, too many connections),
      or the connection is lost during the request, or the insert runs past its 3-second limit
      (BR4.4), or MySQL reports a lock-wait timeout (error 1205; the session's lock waits are
      limited to 2 seconds, NFR Design R-02), THEN answer 503 with message "Feedback could not be saved, try again later." and
      errors empty. No partial row remains; after a lost connection or a timed-out insert the
      feedback may or may not have been saved (BR4.4). No retry is made by the server; the
      person presses Try again.
    violation: 503 in the standard error shape
    source: FR2.6, NFR9

  - id: BR5.2
    statement: Any other unexpected failure is answered 500 with the same message.
    category: policy
    applies_to: every request
    trigger: every other database error once a connection is open (for example a missing or
      mismatched feedback table, or a deadlock), and any other unexpected error
    logic: >
      IF handling fails for a reason not covered by BR1 to BR5.1 THEN answer 500 with message
      "Feedback could not be saved, try again later." and errors empty; no partial row remains.
    violation: 500 in the standard error shape
    source: FR2.6, NFR9

  - id: BR5.3
    statement: Answers and logs carry no internal details and no personal data.
    category: policy
    applies_to: every error answer and the server log
    trigger: any error
    logic: >
      An answer never carries a stack trace, statement text, a table or column name, a database
      host or user, or an exception text. The real cause is written only to the server log: the
      request path, the error type, and the MySQL error code, so a wrong password can be told
      from a missing table. The database's message text is never logged, because some MySQL
      messages quote the submitted value. The log never holds a password or other connection
      secret, and never the submitted email, product or comment.
    violation: none (a design constraint)
    source: NFR1, NFR9

  - id: BR5.4
    statement: The app recovers on its own when the database comes back.
    category: policy
    applies_to: the save path
    trigger: a request after a database failure
    logic: >
      Every request makes its own attempt to reach the database. A failed attempt leaves nothing
      behind that blocks later requests, so once the database is reachable again the next valid
      submission is saved without restarting the app.
    violation: none
    source: FR2.6

  - id: BR5.5
    statement: Every 4xx and 5xx answer uses the standard error shape.
    category: policy
    applies_to: every error answer, including 404, 405 and the framework's own errors
    trigger: any error answer
    logic: >
      The body is exactly message (one sentence) and errors (a list of field and message,
      empty unless BR3.8 applies). No other key appears. The default error bodies of the
      underlying web framework are replaced by this shape.
    violation: none (a design constraint)
    source: NFR9

  # BR6: schema, settings, CORS and tests
  - id: BR6.1
    statement: The table is created only by the create-schema command, and only when missing.
    category: constraint
    applies_to: the feedback table and shared/schema.sql
    trigger: running the create-schema command
    logic: >
      shared/schema.sql is the one definition of the table (contract C3). The command runs it and
      creates the table only if it does not exist; running it again finishes without error and
      leaves existing rows and an existing table unchanged. The running app never creates or
      changes the table.
    violation: the command reports the database error and exits with a failure status
    source: FR2.5

  - id: BR6.2
    statement: Settings come only from the app's own uncommitted settings file and environment.
    category: policy
    applies_to: database connection details, test database details, allowed CORS origins
    trigger: app start, create-schema command start, test start
    logic: >
      Read every setting from submission-api's own .env (never committed) or the environment.
      IF a required setting is missing or empty THEN stop at start with an error naming the
      setting and never fall back to a built-in value. No connection detail appears in code,
      committed configuration, tests or documentation; .env.example holds placeholders only.
    violation: start fails with a message naming the setting
    source: NFR1 (unit-of-work.md U2 implementation notes)

  - id: BR6.3
    statement: Only the configured frontend origins may call the app from a browser.
    category: authorization
    applies_to: every answer and every CORS preflight
    trigger: a request carrying an Origin header
    logic: >
      IF the origin exactly matches one of the configured origins THEN every answer to it,
      error answers included, carries the CORS allow headers, allowing the methods POST and
      OPTIONS and the request header Content-Type, with no credentials.
      IF it does not match THEN no CORS allow header is sent. A wildcard origin is never used.
      Preflight answers come from the CORS layer and are exempt from BR1.5 and BR5.5.
    violation: the browser blocks the call; the server sends no allow header
    source: NFR2

  - id: BR6.4
    statement: Tests run only against a separate test database.
    category: constraint
    applies_to: the unit's test setup
    trigger: the test suite starts
    logic: >
      IF the test database name does not end in "_test", or the main and test settings name the
      same database, THEN stop with an error before touching any database or table.
      Only after that check passes, drop the test table and recreate it from shared/schema.sql
      at the start of each test run, so every run uses the current table definition. Then check
      every behaviour against that table. Shared examples are checked as the table in
      shared/examples/README.md says (the files are loaded by name; the README is not data).
    violation: the test run stops with a message naming the problem
    source: NFR4 (unit-of-work.md U2 test database notes)
```

## Rules summary

| ID | Rule | Category | Answer when broken |
|----|------|----------|--------------------|
| BR1.1 | Body must be declared `application/json` | validation | 422, body message |
| BR1.2 | Body must be one JSON object | validation | 422, body message |
| BR1.3 | Other fields, including id and created_at, are ignored | policy | none |
| BR1.4 | A repeated key takes its last value | policy | none |
| BR1.5 | Only POST on `/api/feedback`; other paths 404, other methods 405 | validation | 404 or 405 |
| BR2.1 | Trim the Unicode White_Space set plus U+FEFF from both ends | calculation | none |
| BR2.2 | Product, email, comment present, text, not blank | validation | 422, "... is required." |
| BR2.3 | Rating a JSON integer 1 to 5 | validation | 422, "Choose a rating from 1 to 5." |
| BR3.1 | Product at most 100 code points | validation | 422 |
| BR3.2 | Product contains no email address | validation | 422 |
| BR3.3 | Email has the address shape; letters are A to Z and a to z only, no case folding | validation | 422 |
| BR3.4 | Email at most 254 code points | validation | 422 |
| BR3.5 | Comment at most 1000 code points | validation | 422 |
| BR3.6 | Comment contains no email address | validation | 422 |
| BR3.7 | What "contains an email address" means: any matching part, whatever surrounds it | validation | used by BR3.2, BR3.6 |
| BR3.8 | All invalid fields in one answer, first failed rule each | policy | 422 |
| BR4.1 | Product key: trim, collapse spaces, lowercase; no normalization | calculation | none |
| BR4.2 | Store trimmed text, otherwise exactly as sent | policy | none |
| BR4.3 | Server sets id; created_at in UTC once, after connecting, just before the insert | policy | none |
| BR4.4 | One row, never a partial one; bound parameters; 3-second insert limit; no uniqueness | constraint | 503 or 500 |
| BR4.5 | Saved: 201 "Feedback submitted" | policy | none |
| BR5.1 | Connection cannot be opened (any reason), is lost, or times out: 503 | policy | 503 |
| BR5.2 | Every other database or unexpected error, such as a missing table: 500 | policy | 500 |
| BR5.3 | No internal details in answers; log the real cause, never secrets or feedback content | policy | none |
| BR5.4 | Recovers without restart | policy | none |
| BR5.5 | Every error in the standard shape | policy | none |
| BR6.1 | Create-schema command is the only table creator, idempotent | constraint | command fails |
| BR6.2 | Settings only from uncommitted settings; missing setting stops start | policy | start fails |
| BR6.3 | CORS only for configured origins, on error answers too | authorization | no allow header |
| BR6.4 | Tests only on a `_test` database distinct from the main one; then drop and recreate the test table each run | constraint | test run stops |

## Field messages (from contract C1)

| Field | First failing rule | Message |
|-------|--------------------|---------|
| product | BR2.2 | Product is required. |
| product | BR3.1 | Product must be 100 characters or fewer. |
| product | BR3.2 | Please remove the email address from this field. |
| email | BR2.2 | Email is required. |
| email | BR3.3 | Enter an email address like name@example.com. |
| email | BR3.4 | Email must be 254 characters or fewer. |
| comment | BR2.2 | Comment is required. |
| comment | BR3.5 | Comment must be 1000 characters or fewer. |
| comment | BR3.6 | Please remove the email address from this field. |
| rating | BR2.3 | Choose a rating from 1 to 5. |
