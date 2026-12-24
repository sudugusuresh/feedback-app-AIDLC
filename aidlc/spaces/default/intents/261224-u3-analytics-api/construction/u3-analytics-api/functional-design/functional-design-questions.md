# Functional Design Questions: u3-analytics-api (Feedback Analytics API)

The lead's approved plan already settles almost everything this unit does: the three GET endpoints and their shapes (`contract-summary.md` C2), the error shape (C5), grouping by `product_key`, rounding half up to one decimal (D1), the tie-break by higher id (D3), the empty answers (FR3.5) and the read-only rule (FR3.7). The questions below are only the few points those documents leave open for this unit.

## Q1. [Product owner] How "A to Z, ignoring case" treats letters outside plain English

The product table is ordered by feedback count, then by display name "A to Z ignoring case", then by `product_key` (`contract-summary.md` C2). For names such as "Éclair", "Straße" or "Ärger", the way case is ignored decides where they land in the table the dashboard shows.

A. Unicode case-folding with no language rules: "STRASSE" and "Straße" compare as equal, and accented letters sort after Z (for example "Zebra" before "Éclair"). Predictable, no extra library. (Recommended)
B. Simple lower-casing: like A, but "Straße" and "STRASSE" stay different.
C. Language-aware alphabetical order (for example "Éclair" next to "Eclair", "Ärger" next to "Arger"): needs a locale library and a chosen language, and can differ between machines.
X. Other (please specify)

[Answer]: A

## Q2. [Developer] How many fractional-second digits `created_at` carries

The contract says `created_at` is ISO 8601 in UTC with a `Z` offset "and up to microseconds", for example `2026-12-24T07:15:56.123456Z` (NFR8). A row saved exactly on a whole second could be sent with or without the fraction.

A. Always six digits, for example `2026-12-24T07:15:56.000000Z`: fixed width, matches the contract example, and the React app parses it the same way every time. (Recommended)
B. Drop the trailing zeros, for example `2026-12-24T07:15:56Z` or `...56.5Z`.
X. Other (please specify)

[Answer]: B

## Q3. [Developer] A `filter` given more than once

`GET /api/analytics/feedback` takes one `filter` of `recent`, `high` or `low`; a missing filter means `recent`, and any other value, including an empty one, answers 400 listing the three values (FR3.6, C2). The documents do not say what happens with `?filter=high&filter=low`.

A. Answer 400 in the standard error shape with the same message that lists `recent`, `high` and `low`: one value only, nothing guessed. (Recommended)
B. Use the first value.
C. Use the last value.
X. Other (please specify)

[Answer]: B

## Q4. [Architect] Edge cases I will settle with these defaults

None of these needs a new feature; each follows from the approved documents. Confirm them, or say which to change.

- **Settings:** the app refuses to start when a required setting in `analytics-api/.env` is missing or invalid, and the error names the setting, never its value (NFR1).
- **MySQL down at start or during use:** the app still starts. Each request tries to connect within the 5-second limit and answers 503 with its section's message; once MySQL is back, requests succeed again without restarting the app (AC2.4.2).
- **Three separate reads:** the products, overall and feedback answers come from three separate requests, so if a feedback is saved between them, the overall `total_count` can briefly differ from the sum of the product counts. This is accepted for version 1; no combined endpoint is added.
- **Other query parameters:** any query parameter other than `filter` is ignored on all three endpoints.
- **Methods:** `HEAD` and an `OPTIONS` that is not a CORS preflight answer 405 like any other method that is not GET (C5: "any method other than GET").
- **Stored rows are trusted:** the app does not re-check rows written by the submission API; the table's CHECK constraint keeps ratings in 1 to 5 (MySQL 8.0.16 or later, as the README says).
- **No cap on products:** the product list has one entry per product group with no limit; paging is out of scope (FR3.1, requirements Out of Scope).
- **Read-back proof (AC1.1.5, AC1.3.5):** the tests insert the quoted, SQL-looking and 1000-emoji values straight into the test table and prove they come back unchanged through the feedback list (product and comment) and the product ratings (display name).

A. All correct
B. Some need changing (say which and how)
X. Other (please specify)

[Answer]: A

## The person's instructions for this unit

Given during this stage's questions, kept here word for word so the design and the later stages follow them:

> I am Dev Two. The lead's plan is at https://github.com/sudugusuresh/feedback-app-AIDLC.git. Take unit u3-analytics-api and build only that unit. If u2-submission-api is pushed but not merged, start early on its pushed branch.
>
> Follow the same decisions as Unit 2 wherever they apply:
> - Python 3.12+, plain "def" FastAPI routes, package named "app", and the same module layout.
> - PyMySQL with connect 5 s, read 3 s and write 3 s, and server lock waits of 2 s. Include cryptography. Pin all packages in requirements.txt.
> - 503 when a connection cannot be opened, is lost or times out. 500 for any other error. Both use the standard error shape and carry CORS headers.
> - Listen on 127.0.0.1:8001 only. Refuse to start if CORS_ORIGINS is empty or contains "*".
> - Log only the error type and MySQL error code. Do not expand ${...} in .env.
> - Tests run only on a database ending in "_test", separate from Unit 2's test database. Test this guard.
> - Never write real database names into documents.
>
> Specific to this unit:
> - Only SELECT queries in the app code, with a test that proves it.
> - Email is never selected or returned.
> - Averages round half up to one decimal in the API.
> - Import no code from submission-api, and do not edit shared/.
