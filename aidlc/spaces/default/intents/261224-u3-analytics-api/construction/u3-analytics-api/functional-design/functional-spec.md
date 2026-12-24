# Functional Specification: u3-analytics-api (Feedback Analytics API)

**Inputs:** `unit-of-work.md` (U3), `unit-of-work-story-map.md` (U3's rows and the split of US1.1, US1.3, US2.4 and US4.1), `stories.md`, `requirements.md` (FR3, FR6.1, NFR1 to NFR4, NFR8, NFR9), `components.md` (FeedbackAnalytics), `contract-summary.md` (C2 paths and shapes, C3 table, C5 error shape), and `functional-design-questions.md` (Q1 = A, Q2 = B, Q3 = B, Q4 = A, and the person's instructions).

**Stories this unit implements** (from `stories.md`): US2.1, US2.2, US2.3 and US2.4 in full for the analytics side; the read-back parts of US1.1 (AC1.1.5) and US1.3 (AC1.3.5); and its own README section and CORS settings for US4.1, whose end-to-end check U1 owns. For AC1.1.6 the person confirmed the split: U2 proves both rows are stored, and U3 proves both are counted (BR1.2).

This file is the source of truth for the unit's workflows. Data shapes are in `entities.md` and decision logic in `rules.md`; the diagram and rules table at the end are derived views of those two files.

## Scope

- Three read-only endpoints on the analytics app, exactly as `contract-summary.md` C2 pins them: `GET /api/analytics/products`, `GET /api/analytics/overall`, `GET /api/analytics/feedback?filter=`.
- Reads only the shared `feedback` table (C3). Writes nothing, edits nothing under `shared/`, and uses no submission-unit code (ADR-002).
- No login (requirements constraints). Cross-origin access only for the configured origins (BR6.2).

## Workflows

Each workflow is a numbered sequence. "Error path" points to WF5.

### WF1. Get product-wise ratings (US2.1)

1. Receive `GET /api/analytics/products`. Any query parameter is ignored (BR5.7).
2. Read, for every stored row, its `id`, `product`, `product_key`, `rating` and `created_at`; never the email (BR4.1). On a database failure go to WF5.
3. Group the rows by stored `product_key`, byte-exact (BR1.1).
4. For each group:
   1. `feedback_count` = number of rows (BR1.2);
   2. `average_rating` = sum of ratings divided by the count, exact decimal, rounded half up to one decimal, as text (BR3.1);
   3. `display_name` = `product` of the row with the latest `created_at`, higher `id` on a tie (BR1.3).
5. Order the entries: count highest first, then `display_name` case-folded A to Z, then `product_key` in byte order (BR1.4).
6. Answer 200 with `{ products: [...] }`; an empty table gives `{ products: [] }` (BR2.5).

Worked example (AC2.1.1): rows "Phone X" 5, "PHONE X" 4, "phone x" 4, "phone  x" 2, all with key "phone x", saved in that order. One entry: count 4, average 15/4 = 3.75, rounded "3.8", display name "phone  x".

### WF2. Get the overall rating (US2.2)

1. Receive `GET /api/analytics/overall`. Any query parameter is ignored (BR5.7).
2. Read the count of rows and the sum of their ratings. On a database failure go to WF5.
3. IF the count is 0 THEN answer 200 with `average_rating: null`, `total_count: 0` (BR2.1, BR2.5).
4. ELSE `average_rating` = sum divided by count, rounded by BR3.1; answer 200 with it and `total_count`.

Worked examples: ratings 5, 5, 5 and 1 give 16/4 = "4.0" with count 4, not the mean of product averages (AC2.2.1); ratings 3, 3, 3 and 4 give 13/4 = 3.25, rounded "3.3" (AC2.2.2).

### WF3. Get up to 10 feedbacks by filter (US2.3)

1. Receive `GET /api/analytics/feedback`. Any query parameter other than `filter` is ignored (BR5.7).
2. Decide the filter (BR2.2):
   1. no `filter` → `recent`;
   2. `filter` given more than once → take the first value only;
   3. the value is exactly `recent`, `high` or `low` → use it;
   4. anything else, empty or in another case → answer 400 with "Unknown filter. Use one of: recent, high, low." and stop.
3. Read the rows' `id`, `product`, `rating`, `comment` and `created_at` (never the email, BR4.1), ordered for the filter (BR2.3), limited to 10 (BR2.4). On a database failure go to WF5.
4. For each row, build a list item with exactly those five fields; product and comment unchanged (BR4.2); `created_at` as ISO 8601 UTC with `Z`, dropping trailing fractional zeros (BR3.2).
5. Answer 200 with `{ filter: <applied>, items: [...] }`; an empty table gives `items: []` (BR2.5).

Order per filter (BR2.3):

| Filter | First key | Then | Then |
|--------|-----------|------|------|
| recent | `created_at` newest first | higher `id` first | |
| high | `rating` highest first | `created_at` newest first | higher `id` first |
| low | `rating` lowest first | `created_at` newest first | higher `id` first |

### WF4. Requests the unit does not serve (US2.4, AC2.4.3)

1. A CORS preflight (`OPTIONS` with the preflight headers) to an analytics path is answered by the CORS handling (BR6.2) and is exempt from the rules below.
2. Any method other than GET on an analytics path, including `HEAD` and a non-preflight `OPTIONS`, answers 405 in the standard error shape; nothing is read or changed (BR5.2).
3. Any other path, including an analytics path with a trailing slash, answers 404 in the standard error shape; there is no redirect (BR5.3).
4. The generated documentation pages (`/docs`, `/redoc`, `/openapi.json`) are turned off, the same as Unit 2, so they also answer 404 (BR5.3).

### WF5. Database failure and unexpected errors (US2.4, AC2.4.2)

1. Each request opens its own access to the database, giving up after 5 seconds; a read that takes longer than its time limit is also given up (BR5.4, person's instruction).
2. IF the access cannot be opened, is lost during the request, or times out THEN answer 503 with the endpoint's message (BR5.4).
3. IF any other error happens, including a missing table, THEN answer 500 with the same endpoint message (BR5.5).
4. Endpoint messages (BR5.6, C5): products "Could not load the product ratings.", overall "Could not load the overall rating.", feedback "Could not load the feedback list.".
5. Every error body is `{ message, errors: [] }`, carries the CORS headers for an allowed origin, and reveals nothing internal. The server log records only the error type and the database error code (BR5.6).
6. There is no automatic retry. The next request tries again, so the unit recovers as soon as the database is back, with no restart (BR6.3).
7. A partial answer is never sent: a failure at any step of WF1 to WF3 turns the whole answer into the error.

### WF6. App start (NFR1, NFR2)

1. Read settings from the unit's own uncommitted settings file; values are taken literally, with no `${...}` expansion (BR6.1).
2. IF a required setting is missing or invalid THEN refuse to start, naming the setting and never its value (BR6.1).
3. IF the allowed-origins list is empty or contains `*` THEN refuse to start (BR6.2).
4. Listen only on the local address, port 8001 (BR6.1).
5. Do not connect to the database at start: the app starts even when it is down (BR6.3).

**Settings this unit reads** (all from `analytics-api`'s own uncommitted settings file, with placeholders only in its committed example file; the exact names follow Unit 2's settings so the two files read alike). No real value, and no real database name, is written in any document.

| Setting | Used by | Invalid when |
|---------|---------|--------------|
| Database host | app and tests | missing or empty |
| Database port | app and tests | missing, not a whole number, or outside 1 to 65535 |
| Database user | app and tests | missing or empty |
| Database password | app and tests | missing (an empty value is allowed only if the database accepts it) |
| Main database name | app; tests (for the guard) | missing or empty |
| Test database name | tests only | missing or empty (checked by the test guard, not at app start); see WF7 for the guard |
| Log level (`LOG_LEVEL`, optional) | app | not one of `CRITICAL`, `ERROR`, `WARNING`, `INFO` or `DEBUG` after trimming, in any letter case. Empty or missing means `INFO`, the same as in Unit 2. Added at the NFR Requirements gate (R-07). |
| Allowed origins (`CORS_ORIGINS`) | app | missing, empty, contains `*`, or an entry that is not a plain origin (scheme, host and optional port, with no path or trailing slash) |

Values are taken literally (no `${...}` expansion). The app refuses to start on any invalid app setting and names the setting, never its value (BR6.1, BR6.2). Each unit has its own test database; this unit never reads Unit 2's settings.

### WF7. Test run safety (NFR4)

1. Read the test database settings from the unit's settings file.
2. IF the test database name does not end in `_test`, or equals the main database name ignoring case, THEN stop with an error before touching any table (BR6.4). The README states that each unit needs its own test database.
3. Only after the guard passes: drop and recreate the test table from `shared/schema.sql`, unchanged, at the start of the run.
4. Empty the table before each test, then insert the rows that test needs directly and call the endpoints.
5. The missing-table test removes the table; the table is recreated from `shared/schema.sql` right after it.
6. The suite includes:
   1. tests of the guard (name without `_test`; name equal to the main one, including a case-only difference);
   2. the read-only proof (BR5.1): every statement the app sends during the endpoint tests is captured, and the test fails if one writes data or changes a table, names the email column, or reads every column at once; session time-limit statements are allowed; test setup statements are not part of the proof;
   3. the read-back tests for AC1.1.5 (quoted and SQL-looking text, through the feedback list and the product display name) and AC1.3.5 (1000 emoji in a comment, through the feedback list);
   4. no answer carries an email field (BR4.1), and every success answer has exactly the contract's fields (closed shapes, C2);
   5. every error answer is the standard shape, a message plus an empty `errors` list (C5);
   6. CORS headers on error answers for an allowed origin, a 500 included (BR6.2), and no allow header for an origin that is not configured;
   7. 405 for POST, PUT, PATCH and DELETE on each analytics path, with no data changed (BR5.2);
   8. 404 for an unknown path, for an analytics path with a trailing slash, and for `/docs`, `/redoc` and `/openapi.json` (BR5.3);
   9. the 503 and 500 answers with each endpoint's message (BR5.4, BR5.5).

## States

The unit holds no state between requests and changes no data, so no entity has a lifecycle. The only transition it shows is per request, between the database being reachable and not:

```mermaid
stateDiagram-v2
  [*] --> Reachable
  Reachable --> Unreachable: access cannot be opened, is lost or times out
  Unreachable --> Reachable: a later request opens access
  Reachable --> Reachable: request answered 200 or 4xx
  Unreachable --> Unreachable: request answered 503
```

<!-- Text fallback: each request starts by trying to reach the database. While it is reachable, requests answer 200 (or a 4xx for a bad request). While it is not, each request answers 503. A later request that reaches it answers normally again; no restart is needed. -->

## Entity relationships (derived from entities.md)

```mermaid
erDiagram
  StoredFeedback }o--|| ProductRating : "grouped by product_key"
  StoredFeedback ||--o| FeedbackListItem : "selected into"
  StoredFeedback }o--|| OverallRating : "all rows contribute"
  ProductRatingList ||--o{ ProductRating : contains
  FeedbackList ||--o{ FeedbackListItem : "contains up to 10"
  FeedbackList ||--|| FeedbackFilter : "applied filter"
```

<!-- Text fallback: many StoredFeedback rows group into one ProductRating by product_key; each StoredFeedback can become one FeedbackListItem; every StoredFeedback contributes to the single OverallRating. A ProductRatingList holds the ProductRatings; a FeedbackList holds up to 10 FeedbackListItems and names the FeedbackFilter applied. ErrorAnswer stands alone. -->

## Rules summary (derived from rules.md)

| Area | Rules |
|------|-------|
| Product ratings | BR1.1 group by stored key; BR1.2 count every row; BR1.3 display name from the latest row; BR1.4 fixed order with case-folding |
| Overall and list | BR2.1 mean of all ratings; BR2.2 filter choice (first value wins); BR2.3 orders with tie-break; BR2.4 at most 10; BR2.5 empty is success |
| Formats | BR3.1 exact decimals, half up, one decimal; BR3.2 UTC with Z, no trailing zeros |
| Privacy and text | BR4.1 no email read or returned; BR4.2 text unchanged, bound parameters only |
| Read-only and errors | BR5.1 read statements only; BR5.2 405; BR5.3 404; BR5.4 503; BR5.5 500; BR5.6 error shape and messages; BR5.7 extra parameters ignored |
| Settings and tests | BR6.1 own settings, literal values, local address; BR6.2 CORS; BR6.3 starts without the database; BR6.4 test database guard |

## Accepted limits (version 1)

- The three endpoints are separate reads, so a feedback saved between them can make the overall `total_count` briefly differ from the sum of product counts (Q4 default).
- The product list has no cap (FR3.1; paging is out of scope).
- Stored rows are trusted as written by U2 (Q4 default).

## Carried to later stages

The person's technical instructions recorded in `functional-design-questions.md` (language version, route style, database driver and its time limits, pinned packages, logging detail) shape NFR Requirements, NFR Design and Code Generation; this design is written so they fit unchanged.

- **Package name:** this unit's Python package is `app`, as the person asked to match Unit 2. That replaces the name `feedback_analytics` in `unit-of-work.md` for this unit. The shared plan file is not edited here; the change is proposed to the lead (`lead-proposals.md`).
- **Contract notes and story split:** the C2 clarifications (trailing fractional zeros dropped from `created_at`; the first of repeated `filter` values is used) and the AC1.1.6 split are proposed to the lead in `lead-proposals.md`. Work continues without waiting for that answer.
