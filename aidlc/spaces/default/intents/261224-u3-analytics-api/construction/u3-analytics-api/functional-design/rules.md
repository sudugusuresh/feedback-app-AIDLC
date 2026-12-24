# Business Rules: u3-analytics-api (Feedback Analytics API)

**Inputs:** `unit-of-work.md` (U3 responsibilities and boundaries), `unit-of-work-story-map.md` (which criteria U3 owns), `stories.md` (acceptance criteria and D1, D3, D6), `requirements.md` (FR3, FR6.1, NFR1 to NFR4, NFR8, NFR9), `components.md` (FeedbackAnalytics behaviour), `contract-summary.md` (C2, C3, C5 and the rules for every HTTP contract), and `functional-design-questions.md` (Q1 = A, Q2 = B, Q3 = B, Q4 = A, and the person's instructions recorded there).

Entities are named as in `entities.md`.

```yaml
rules:
  # Group 1: product-wise ratings (US2.1)
  - id: BR1.1
    statement: One ProductRating per distinct stored product_key.
    category: calculation
    applies_to: ProductRatingList
    trigger: product ratings are requested
    logic: >
      Group every StoredFeedback by its stored product_key, compared byte for byte, so "café" and "cafe" stay
      separate groups. The key is never rebuilt or re-normalised here; U2 builds it (FR6.1, ADR-007).
    violation: not applicable (derived)
    source: [FR3.1, FR6.1]
  - id: BR1.2
    statement: Every stored row counts once, repeat submissions included.
    category: calculation
    applies_to: ProductRating.feedback_count, OverallRating.total_count
    trigger: product ratings or the overall rating are requested
    logic: IF a row exists THEN it is counted once in its group and once in the total. No row is merged or skipped, even when the same email submitted it.
    violation: not applicable (derived)
    source: [FR3.1, FR3.2]
  - id: BR1.3
    statement: The display name is the product spelling of the group's most recent feedback.
    category: calculation
    applies_to: ProductRating.display_name
    trigger: product ratings are requested
    logic: >
      Within a group, take the row with the latest created_at; IF two rows share that created_at THEN the higher id wins (D3).
      Its product is used exactly as stored.
    violation: not applicable (derived)
    source: [FR3.1, D3]
  - id: BR1.4
    statement: Product entries have one fixed order.
    category: policy
    applies_to: ProductRatingList.products
    trigger: product ratings are requested
    logic: >
      Order by feedback_count, highest first; THEN by display_name A to Z ignoring case, where case is ignored by
      Unicode case-folding with no language rules (Q1 = A: "Straße" and "STRASSE" compare equal; accented letters sort
      after Z); THEN by product_key ascending in byte order. The order is fixed by these rules, never by the database's
      default ordering.
    violation: not applicable (derived)
    source: [FR3.1]

  # Group 2: overall rating and the filtered list (US2.2, US2.3)
  - id: BR2.1
    statement: The overall rating is the mean of every individual rating.
    category: calculation
    applies_to: OverallRating
    trigger: the overall rating is requested
    logic: >
      total_count = the number of rows. IF total_count is 0 THEN average_rating is null.
      ELSE average_rating = the sum of all ratings divided by total_count, rounded by BR3.1.
      It is never the mean of the product averages (AC2.2.1).
    violation: not applicable (derived)
    source: [FR3.2, FR3.5]
  - id: BR2.2
    statement: The filter is read from one query value, and only recent, high and low are accepted.
    category: validation
    applies_to: FeedbackFilter
    trigger: the feedback list is requested
    logic: >
      IF no filter is given THEN recent. IF filter is given more than once THEN only the first value is used (Q3 = B).
      IF that value is exactly recent, high or low (lower case) THEN it is used.
      ELSE (any other value, an empty value, or another case) the request is refused.
    violation: "400 with the standard error shape, empty errors, and the message: Unknown filter. Use one of: recent, high, low."
    source: [FR3.6]
  - id: BR2.3
    statement: Each filter has one fixed order with the D3 tie-break.
    category: policy
    applies_to: FeedbackList.items
    trigger: the feedback list is requested
    logic: >
      recent: created_at newest first, THEN higher id first.
      high: rating highest first, THEN created_at newest first, THEN higher id first.
      low: rating lowest first, THEN created_at newest first, THEN higher id first.
    violation: not applicable (derived)
    source: [FR3.3, D3]
  - id: BR2.4
    statement: The list holds at most 10 items.
    category: constraint
    applies_to: FeedbackList.items
    trigger: the feedback list is requested
    logic: Take the first 10 rows in the BR2.3 order; fewer when fewer exist.
    violation: not applicable (derived)
    source: [FR3.3]
  - id: BR2.5
    statement: No data is a valid, successful answer.
    category: policy
    applies_to: ProductRatingList, OverallRating, FeedbackList
    trigger: any analytics endpoint is called while the table is empty
    logic: Answer success with an empty products list, average_rating null with total_count 0, and an empty items list with the filter applied.
    violation: not applicable
    source: [FR3.5]

  # Group 3: number and time formats
  - id: BR3.1
    statement: Averages use exact decimals and round half up to one decimal.
    category: calculation
    applies_to: ProductRating.average_rating, OverallRating.average_rating
    trigger: an average is produced
    logic: >
      Divide the whole-number sum by the count in exact decimal arithmetic (never binary floating point), round half up to
      one decimal, and send it as text with exactly one decimal: 3.25 becomes "3.3", 3.75 becomes "3.8", 4 becomes "4.0".
      The rounding is done in this unit, not left to the database or the UI.
    violation: not applicable (derived)
    source: [FR3.1, FR3.2, D1]
  - id: BR3.2
    statement: created_at is sent as ISO 8601 UTC with Z and no trailing fractional zeros.
    category: policy
    applies_to: FeedbackListItem.created_at
    trigger: a list item is produced
    logic: >
      The stored value is read as UTC. It is written as date, T, time and Z. The fraction of a second keeps its
      significant digits only, up to six (Q2 = B): 07:15:56.123456Z, 07:15:56.5Z, and 07:15:56Z when the fraction is zero.
    violation: not applicable (derived)
    source: [NFR8]

  # Group 4: privacy and text
  - id: BR4.1
    statement: Email is never read and never returned.
    category: policy
    applies_to: every answer
    trigger: any analytics endpoint is called
    logic: >
      The email column is never selected: every read names its columns, and none names email. Every answer carries
      only the fields the contract lists (C2: closed shapes), so no email can appear in any field (FR3.4).
    violation: not applicable (the BR5.1 statement capture fails on any statement naming email, and a test proves no answer has an email field)
    source: [FR3.4]
  - id: BR4.2
    statement: Stored text is returned exactly as stored.
    category: policy
    applies_to: FeedbackListItem.product, FeedbackListItem.comment, ProductRating.display_name
    trigger: text is put in an answer
    logic: >
      Product and comment are returned unchanged: no trimming, escaping, normalisation or truncation. Quotes,
      SQL-looking text and 1000 emoji come back intact (AC1.1.5, AC1.3.5). Every value reaches the database only as a
      bound parameter, never as part of a statement's text (NFR3).
    violation: not applicable (a read-back test proves it)
    source: [NFR3, FR3.3]

  # Group 5: read-only, methods and error answers (US2.4)
  - id: BR5.1
    statement: The unit only reads.
    category: constraint
    applies_to: the whole unit
    trigger: always
    logic: >
      The app issues read statements only, never a statement that creates, changes or deletes data or schema.
      It offers no endpoint that writes. A test captures every statement the app sends to the database while the
      endpoint tests run, and fails if any statement writes data or changes a table, names the email column, or
      reads every column at once ("select all columns"). Statements that only set the session's own time limits
      are allowed. The proof covers the app's own statements, not the tests' setup statements (person's instruction).
    violation: not applicable (enforced by design and test)
    source: [FR3.7]
  - id: BR5.2
    statement: Only GET is allowed on the analytics paths.
    category: validation
    applies_to: the three analytics paths
    trigger: a request with any other method arrives
    logic: >
      IF the method is not GET THEN answer 405 (POST, PUT, PATCH, DELETE, HEAD, and an OPTIONS that is not a CORS
      preflight). A CORS preflight is answered by the CORS handling and is exempt (C5, Q4 default). No data changes.
    violation: 405 with the standard error shape and empty errors
    source: [FR3.7, NFR9]
  - id: BR5.3
    statement: Unknown paths answer 404.
    category: validation
    applies_to: every path other than the three analytics paths
    trigger: a request to any other path, including a trailing slash
    logic: >
      IF the path is not exactly one of the three THEN answer 404; there is never a redirect. The generated
      documentation pages (/docs, /redoc, /openapi.json) are turned off, the same as Unit 2, so they answer 404 too.
    violation: 404 with the standard error shape and empty errors
    source: [NFR9]
  - id: BR5.4
    statement: An unreachable database answers 503, never an empty success.
    category: policy
    applies_to: every analytics endpoint
    trigger: a connection cannot be opened within 5 seconds, is lost, or a read times out
    logic: Answer 503 with the endpoint's message (BR5.6). The request is not retried by the app.
    violation: 503 with the standard error shape and empty errors
    source: [FR3.5, NFR9]
  - id: BR5.5
    statement: Any other failure answers 500.
    category: policy
    applies_to: every analytics endpoint
    trigger: any unexpected error, including a missing table
    logic: Answer 500 with the same endpoint message as BR5.4.
    violation: 500 with the standard error shape and empty errors
    source: [NFR9]
  - id: BR5.6
    statement: Every error answer uses the standard shape and reveals nothing internal.
    category: policy
    applies_to: every 4xx and 5xx answer
    trigger: an error answer is produced
    logic: >
      Body is message plus an empty errors list (C5). The 503 and 500 messages are, per endpoint:
      products "Could not load the product ratings.", overall "Could not load the overall rating.",
      feedback "Could not load the feedback list.". No answer carries a stack trace, statement, table or column name,
      host, user, database name or exception text. The server log records only the error type and the database error
      code (person's instruction). Error answers to an allowed origin carry the CORS headers (BR6.2).
    violation: not applicable
    source: [NFR9]
  - id: BR5.7
    statement: Query parameters other than filter are ignored.
    category: policy
    applies_to: the three analytics paths
    trigger: a request carries any other query parameter
    logic: The extra parameter has no effect and causes no error (Q4 default).
    violation: not applicable
    source: [FR3.3]

  # Group 6: settings and test safety
  - id: BR6.1
    statement: Settings come only from the unit's own uncommitted settings file and are checked at start.
    category: constraint
    applies_to: app start
    trigger: the app starts
    logic: >
      Database details and allowed origins are read from the unit's own settings file, never from code or from U2.
      Values are taken literally: a ${...} in a value is not expanded. IF a required setting is missing or invalid THEN
      the app refuses to start, naming the setting and never its value. The app listens only on the local address,
      port 8001 (person's instruction). The settings and what makes each invalid are listed in functional-spec.md
      WF6 ("Settings this unit reads").
    violation: start refused with a message naming the setting
    source: [NFR1]
  - id: BR6.2
    statement: Cross-origin access is allowed only for the configured origins.
    category: authorization
    applies_to: every answer
    trigger: a request carries an Origin
    logic: >
      Allowed origins are exact strings from settings. IF the list is empty or contains "*" THEN the app refuses to
      start (person's instruction). Allowed methods are GET and OPTIONS, the only allowed request header is
      Content-Type, and no credentials. An origin not configured gets no allow header.
    violation: no allow header (the browser blocks the call), or start refused
    source: [NFR2]
  - id: BR6.3
    statement: The app runs without the database and recovers by itself.
    category: policy
    applies_to: app start and every request
    trigger: the database is down at start or comes back later
    logic: >
      The app starts even when the database cannot be reached. Each request opens its own access to the database;
      while it is down the request answers per BR5.4, and once it is back requests succeed with no restart (Q4 default).
    violation: not applicable
    source: [FR3.5]
  - id: BR6.4
    statement: Tests touch only a dedicated test database.
    category: constraint
    applies_to: the unit's test suite
    trigger: the tests start
    logic: >
      IF the test database name does not end in _test, OR it equals the main database name ignoring case, THEN the
      tests stop with an error before touching any table. Only after the guard passes, the test table is dropped and
      recreated from shared/schema.sql (which this unit never edits) at the start of the run, emptied before each
      test, and recreated after the missing-table test. The README states that each unit needs its own test
      database. A test proves the guard (person's instruction).
    violation: test run stops with an error
    source: [NFR4]
```

## Rules summary

| ID | Rule | Category | Source |
|----|------|----------|--------|
| BR1.1 | One product entry per stored product_key, byte-exact | calculation | FR3.1, FR6.1 |
| BR1.2 | Every row counts once, repeats included | calculation | FR3.1, FR3.2 |
| BR1.3 | Display name from the group's most recent row (higher id breaks ties) | calculation | FR3.1, D3 |
| BR1.4 | Count desc, then case-folded name A to Z, then key bytes | policy | FR3.1 |
| BR2.1 | Overall = mean of every rating; null with 0 when empty | calculation | FR3.2, FR3.5 |
| BR2.2 | Filter: missing means recent, first value wins, else 400 | validation | FR3.6 |
| BR2.3 | recent / high / low orders, newest first, higher id first | policy | FR3.3, D3 |
| BR2.4 | At most 10 items | constraint | FR3.3 |
| BR2.5 | Empty data is a valid success | policy | FR3.5 |
| BR3.1 | Exact decimals, round half up, one decimal as text | calculation | D1 |
| BR3.2 | ISO 8601 UTC with Z, no trailing fractional zeros | policy | NFR8 |
| BR4.1 | Email never read, never returned | policy | FR3.4 |
| BR4.2 | Stored text returned unchanged; values only as bound parameters | policy | NFR3 |
| BR5.1 | Read statements only, proven by capturing every app statement | constraint | FR3.7 |
| BR5.2 | Non-GET methods answer 405 | validation | FR3.7, NFR9 |
| BR5.3 | Unknown paths, and the turned-off documentation pages, answer 404 | validation | NFR9 |
| BR5.4 | Database unreachable, lost or timed out answers 503 | policy | FR3.5, NFR9 |
| BR5.5 | Any other error answers 500 | policy | NFR9 |
| BR5.6 | Standard error shape, section messages, nothing internal | policy | NFR9 |
| BR5.7 | Other query parameters ignored | policy | FR3.3 |
| BR6.1 | Own settings file, literal values, refuse to start if invalid | constraint | NFR1 |
| BR6.2 | CORS only for configured origins; empty or "*" refuses start | authorization | NFR2 |
| BR6.3 | Starts without the database, recovers without restart | policy | FR3.5 |
| BR6.4 | Tests only on a database ending in _test that differs from the main one (ignoring case) | constraint | NFR4 |
