# Contract Summary: Product Feedback Application

**Inputs:**
- `unit-of-work.md` and `unit-of-work-dependency.md` (U1, U2, U3 and their edges);
- `components.md` and `decisions.md` (ADR-001 to ADR-008);
- `requirements.md` (FR2, FR3, FR6, NFR2, NFR8, NFR9);
- the refined mockups' `interaction-spec.md`;
- the answers in `contract-design-questions.md`: Q1 to Q4 = A.

This file closes requirements open question OQ2: the paths, request and response shapes, and status codes are pinned here, before U1 is built.

This file is the contract. FastAPI's generated `/docs` and `/openapi.json` are not: for example, they show FastAPI's default 422 body, which the apps replace with the C5 shape.

## Contracts

| # | Provider Unit | Consumer | Mechanism | Owner |
|---|---------------|----------|-----------|-------|
| C1 | U2 u2-submission-api | U1 u1-frontend-ui | Sync HTTP/JSON (REST), `POST /api/feedback` on port 8000 | U2 |
| C2 | U3 u3-analytics-api | U1 u1-frontend-ui | Sync HTTP/JSON (REST), three `GET /api/analytics/...` endpoints on port 8001 | U3 |
| C3 | U2 u2-submission-api | U3 u3-analytics-api | Shared database schema: the MySQL `feedback` table, defined in `shared/schema.sql` | U2 |
| C4 | U2 u2-submission-api | U1 u1-frontend-ui (tests only) | Shared test data: `shared/examples/*.json` | U2 |
| C5 | U2 and U3 | U1 u1-frontend-ui | The standard error shape, used by every 4xx and 5xx answer of both APIs | U2 and U3 together (one shape, checked by both test suites) |

There is no external or public API. Both APIs run on the local machine, need no login, and allow only the React origin through CORS.

## Rules that hold for every HTTP contract (C1, C2, C5)

- **Format:** JSON in UTF-8, with `Content-Type: application/json`. Field names are snake_case.
- **Base URLs:** U1 reads two base URLs from `frontend/.env`:
  - `VITE_SUBMISSION_API_URL`, for example `http://localhost:8000`;
  - `VITE_ANALYTICS_API_URL`, for example `http://localhost:8001`.

  The example values go in `.env.example`.
- **Paths:**
  - Base URLs have no trailing slash. Paths are used exactly as written, with no trailing slash.
  - The apps never redirect; a path with a trailing slash is a 404.
- **CORS:**
  - Each app allows only the origins named in its own settings, for example `http://localhost:3000`, never `*`. U2 allows `POST` and `OPTIONS`, and U3 allows `GET` and `OPTIONS`. The only request header allowed is `Content-Type`, and no credentials are sent.
  - Origins are exact strings, so `http://127.0.0.1:3000` is a different origin from `http://localhost:3000`. The README names the exact address to open, which matches the configured origin.
  - Every answer to an allowed origin carries the CORS headers, error answers included (422, 400, 404, 405, 500, 503). Each provider's tests check this on at least one error answer, including a 500.
  - Preflight (`OPTIONS`) answers come from the CORS layer. They are exempt from the standard error shape and from the 405 rule.
- **Timeout:** U1 abandons any call after 10 seconds (D4).
- **No automatic retries:** the person presses Try again, and a double save is accepted (requirements A9).
- **Dates:** `created_at` is ISO 8601 in UTC with a `Z` offset and up to microseconds, for example `2026-12-24T07:15:56.123456Z` (NFR8).
- **Averages:** text with exactly one decimal, for example `"4.0"` or `"3.8"`. They are computed with exact decimals and rounded half up (D1). U1 shows them as given.
- **No email:** no answer from U3 carries an email address in any field (FR3.4).
- **Unknown fields:** consumers ignore fields they do not know, so an additive change is safe (see Ownership rules).
- **Closed schemas:** schemas marked `additionalProperties: false` describe what the providers send, and the providers' own tests enforce them. U1 checks a body only for its required fields with the right types. It ignores any other field and never passes it on, so an extra `email` is never shown (AC3.4.3). A body that fails that check is "not in the expected shape".
- **Whitespace:**
  - "Trimming" and "blank" use one set of characters: Unicode White_Space, plus U+FEFF.
  - U2 (Python) and U1 (JavaScript) both trim exactly that set from both ends, rather than relying on `str.strip()` or `String.prototype.trim()`, which differ.
  - A value that is empty after trimming is blank.
  - `shared/examples/trimming.json` includes examples for U+FEFF, U+0085, U+00A0 and U+3000, so both suites prove the same result.
- **Database connect timeout:** both apps give up connecting to MySQL after 5 seconds, so they can answer 503 before U1's 10-second timeout.

## C5: The standard error shape

Every 4xx and 5xx answer from either API has this body (NFR9):

```yaml
# shared schema: ErrorResponse (used by C1 and C2)
ErrorResponse:
  type: object
  required: [message, errors]
  additionalProperties: false
  properties:
    message:
      type: string
      description: One human-readable sentence summing up the problem.
    errors:
      type: array
      description: One entry per invalid form field; empty when no form field is at fault.
      items:
        type: object
        required: [field, message]
        additionalProperties: false
        properties:
          field:
            type: string
            enum: [product, email, comment, rating]
          message:
            type: string
            description: Human-readable message shown under that field.
```

**Status codes (Q2 = A):**

| Status | When | `errors` |
|--------|------|----------|
| 201 | U2 saved one feedback | (success body, not an error) |
| 422 | U2: one or more fields invalid (FR2.2) | one entry per invalid field, for the first rule it fails (see C1 "Field messages") |
| 422 | U2: the body is empty, not JSON, or not a JSON object | empty; `message` is "The request body must be a JSON object." |
| 400 | U3: unknown filter value (FR3.6) | empty; `message` lists `recent`, `high` and `low` |
| 404 | Either app: unknown path | empty |
| 405 | U3: any method other than GET; U2: any method other than POST on `/api/feedback` (AC2.4.3) | empty |
| 503 | Either app: MySQL cannot be reached within the 5-second connect timeout, or the connection is lost during the request (FR2.6, AC2.4.2) | empty; U2's `message` is "Feedback could not be saved, try again later."; U3's `message` is its section's dashboard text (below) |
| 500 | Either app: any other unexpected error, including a missing table | empty; same `message` texts as 503 |

**No internal details:** no answer ever carries a stack trace, SQL, a table or column name, a database host or user, or an exception text. The cause goes only to the server log.

**U3's 503 and 500 messages reuse the dashboard's error texts:**

| Endpoint | `message` |
|----------|-----------|
| `/api/analytics/overall` | Could not load the overall rating. |
| `/api/analytics/products` | Could not load the product ratings. |
| `/api/analytics/feedback` | Could not load the feedback list. |

**How U1's ApiClient maps a submission answer (R-05, the interaction spec):**

| Answer from U2 | ApiClient result | What the form shows |
|----------------|------------------|---------------------|
| 201, whatever the body (success is decided on status alone) | success | "Feedback submitted" |
| 422 whose `errors` entries all name `product`, `email`, `comment` or `rating` (at least one) | field errors | each `errors[].message` under its field |
| no answer (network error) or any 5xx, whatever its body | could not submit | "Your feedback could not be submitted. Please try again." |
| no answer within 10 seconds | timeout | "The server took too long to answer. Please try again." |
| any other answer: a 4xx with empty `errors`, a 422 naming an unknown field, 404, 405, or a 4xx body not in this shape | not confirmed | "Something went wrong. Your feedback was not confirmed. Please try again." |

The status decides first: any 5xx is "could not submit" before its body is looked at. The order of `errors` carries no meaning, and U1 puts the entries into form order itself for the focus rule.

Each analytics call gives data, could not load (no answer, any 4xx or 5xx, or a body not in the expected shape), or timeout, separately for each section.

## C1: Submit feedback (U2 to U1)

```yaml
openapi: 3.0.3
info:
  title: Feedback Submission API (U2)
  version: "1.0"
servers:
  - url: http://localhost:8000
paths:
  /api/feedback:
    post:
      summary: Check and save one feedback
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/FeedbackRequest'
      responses:
        '201':
          description: Saved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SubmitSuccess'
        '422':
          description: One or more fields invalid, or the body is not a JSON object
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
        '404':
          description: Unknown path
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
        '405':
          description: Method other than POST
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
        '500':
          description: Unexpected error
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
        '503':
          description: MySQL cannot be reached; nothing saved
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
components:
  schemas:
    FeedbackRequest:
      type: object
      required: [product, email, comment, rating]
      properties:
        product:
          type: string
          description: Trimmed, then 1 to 100 code points; must not contain an email address (FR6.2, FR6.4)
        email:
          type: string
          description: Trimmed, then 1 to 254 code points; format check only (FR6.3)
        comment:
          type: string
          description: Trimmed, then 1 to 1000 code points; must not contain an email address (FR6.2, FR6.4)
        rating:
          type: integer
          minimum: 1
          maximum: 5
          description: A JSON whole number; 4.0, true, "4" and null are rejected (D6)
    SubmitSuccess:
      type: object
      required: [message]
      properties:
        message:
          type: string
          enum: ["Feedback submitted"]
    ErrorResponse:
      type: object
      required: [message, errors]
      additionalProperties: false
      properties:
        message:
          type: string
        errors:
          type: array
          items:
            type: object
            required: [field, message]
            additionalProperties: false
            properties:
              field:
                type: string
                enum: [product, email, comment, rating]
              message:
                type: string
```

**Field rules:**
- **Unknown fields:** extra fields in the request are ignored and not stored.
- **Messages:** every invalid field gets exactly one entry, for the first rule it fails in the order below. That order is the interaction spec's "Rule order". The texts are the interaction spec's own field messages, so the browser and the API say the same thing.

**Field messages (U2):**

| Field | Rule, in order | `message` |
|-------|----------------|-----------|
| product | missing, null, not text, or blank after trimming | Product is required. |
| product | over 100 code points after trimming | Product must be 100 characters or fewer. |
| product | contains an email address (FR6.4) | Please remove the email address from this field. |
| email | missing, null, not text, or blank after trimming | Email is required. |
| email | fails the format check (FR6.3) | Enter an email address like name@example.com. |
| email | over 254 code points after trimming | Email must be 254 characters or fewer. |
| comment | missing, null, not text, or blank after trimming | Comment is required. |
| comment | over 1000 code points after trimming | Comment must be 1000 characters or fewer. |
| comment | contains an email address (FR6.4) | Please remove the email address from this field. |
| rating | missing, null, not a JSON whole number (3.5, 4.0, true, "4"), or outside 1 to 5 | Choose a rating from 1 to 5. |

Wrong types and bad rating values reuse the existing texts, so no new wording is added.
- **Nothing saved on failure:** when any field fails, nothing is saved.
- **On success:** exactly one row is written, with `created_at` set by the server in UTC (FR2.3).

## C2: Read analytics (U3 to U1)

```yaml
openapi: 3.0.3
info:
  title: Feedback Analytics API (U3)
  version: "1.0"
servers:
  - url: http://localhost:8001
paths:
  /api/analytics/products:
    get:
      summary: Product-wise ratings (FR3.1)
      responses:
        '200':
          description: One entry per product_key; ordered by feedback_count desc, then display_name A to Z ignoring case, then product_key ascending in byte order (this order is the contract and does not depend on the database's default collation); empty list when no data
          content:
            application/json:
              schema:
                type: object
                required: [products]
                properties:
                  products:
                    type: array
                    items:
                      $ref: '#/components/schemas/ProductRating'
        '503':
          $ref: '#/components/responses/Error'
        '500':
          $ref: '#/components/responses/Error'
  /api/analytics/overall:
    get:
      summary: Overall rating (FR3.2)
      responses:
        '200':
          description: average_rating is null and total_count is 0 when no data
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/OverallRating'
        '503':
          $ref: '#/components/responses/Error'
        '500':
          $ref: '#/components/responses/Error'
  /api/analytics/feedback:
    get:
      summary: Up to 10 feedbacks by filter (FR3.3, FR3.6)
      parameters:
        - name: filter
          in: query
          required: false
          schema:
            type: string
            enum: [recent, high, low]
            default: recent
          description: Lower case only; a missing filter means recent; any other value, including an empty one, gives 400
      responses:
        '200':
          description: recent is newest first; high is highest rating first; low is lowest rating first; equal ratings newest first; equal created_at, higher id first (D3); empty items when no data
          content:
            application/json:
              schema:
                type: object
                required: [filter, items]
                properties:
                  filter:
                    type: string
                    enum: [recent, high, low]
                  items:
                    type: array
                    maxItems: 10
                    items:
                      $ref: '#/components/schemas/FeedbackListItem'
        '400':
          $ref: '#/components/responses/Error'
        '503':
          $ref: '#/components/responses/Error'
        '500':
          $ref: '#/components/responses/Error'
components:
  responses:
    Error:
      description: Standard error shape (C5); also used for 404 on unknown paths and 405 for any method other than GET
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
  schemas:
    ProductRating:
      type: object
      required: [product_key, display_name, feedback_count, average_rating]
      additionalProperties: false
      properties:
        product_key:
          type: string
          description: The grouping key (FR6.1); stable, so U1 can use it as a list key
        display_name:
          type: string
          description: The product spelling of the group's most recent feedback (D3)
        feedback_count:
          type: integer
          minimum: 1
        average_rating:
          type: string
          pattern: '^[1-5]\.[0-9]$'
          example: "4.5"
    OverallRating:
      type: object
      required: [average_rating, total_count]
      additionalProperties: false
      properties:
        average_rating:
          type: string
          nullable: true
          pattern: '^[1-5]\.[0-9]$'
          example: "3.8"
        total_count:
          type: integer
          minimum: 0
    FeedbackListItem:
      type: object
      required: [id, product, rating, comment, created_at]
      additionalProperties: false
      properties:
        id:
          type: integer
        product:
          type: string
          description: As submitted, after trimming
        rating:
          type: integer
          minimum: 1
          maximum: 5
        comment:
          type: string
        created_at:
          type: string
          format: date-time
          example: "2026-12-24T07:15:56.123456Z"
    ErrorResponse:
      type: object
      required: [message, errors]
      additionalProperties: false
      properties:
        message:
          type: string
        errors:
          type: array
          maxItems: 0
          description: Always empty for U3, which takes no form fields
          items:
            type: object
```

**Notes:**
- `additionalProperties: false` on every analytics item means no email field can appear, and U3's tests check for this (FR3.4, AC3.4.3).
- `id` in FeedbackListItem is not listed in FR3.3. It is added here, as an approved part of the list item shape (Domain Design R-06), so that U1 has a stable list key.

## C3: The shared feedback table (U2 to U3)

```yaml
# shared schema: the MySQL table defined in shared/schema.sql (ADR-008)
table: feedback
charset: utf8mb4
create: CREATE TABLE IF NOT EXISTS (run by U2's create-schema command; loaded by both test suites)
columns:
  - {name: id,          type: "BIGINT UNSIGNED", nullable: false, extra: "AUTO_INCREMENT PRIMARY KEY", note: "grows in saving order; tie-break"}
  - {name: product,     type: "VARCHAR(100)",    nullable: false, note: "as typed after trimming"}
  - {name: product_key, type: "VARCHAR(300)",    nullable: false, collation: utf8mb4_bin, index: true, note: "lower case, repeated spaces collapsed; built only by U2"}
  - {name: email,       type: "VARCHAR(254)",    nullable: false, note: "never returned by U3"}
  - {name: comment,     type: "VARCHAR(1000)",   nullable: false}
  - {name: rating,      type: TINYINT,           nullable: false, check: "rating BETWEEN 1 AND 5"}
  - {name: created_at,  type: "DATETIME(6)",     nullable: false, note: "always UTC, set by U2"}
writers: [U2]
readers: [U3]
access:
  account: "one MySQL admin account, named by the person, used by U2, U3, both test suites and the create-schema command (decided at Delivery Planning; replaces the per-unit users)"
  where_kept: "only in each app's uncommitted .env; never in code, committed config, tests or docs"
  u3_read_only: "by code only: no write endpoint, SELECT statements only, and tests check that write methods answer 405"
  databases: "one development database and one test database per API (U2 test, U3 test), created by the README SQL script"
test_guard: "each test setup stops with an error, before touching any table, when the test database name does not end in _test or when the main and test settings name the same database"
```

## C4: Shared test examples (U2 to U1)

```yaml
# shared schema: each file under shared/examples/ (ADR-005)
files: [email-in-text.json, length.json, trimming.json, email-format.json]
file: array of Example
Example:
  input: string                 # the text to check
  expected: accept | reject
  reason: string                # short reason
  field: product | email | comment   # optional; when absent, the example applies to every field the file covers
readers: [U2 pytest suite, U1 Vitest suite]
```

## Contract ownership rules

- **Owners:**
  - U2 owns C1, C3 and C4.
  - U3 owns C2.
  - C5 is shared: both apps return the one shape written here, and each app's test suite checks it.
- **This file is the source of truth.** The provider's code is built to match it, and U1 is built against it with the API calls mocked.
- **Additive changes** are safe:
  - a new optional request field;
  - a new response field;
  - a new endpoint.

  The provider's pull request updates this file. Consumers ignore unknown fields.
- **Never safe, and never allowed without the person's approval:**
  - any field that carries an email address in a U3 answer (FR3.4);
  - any endpoint on U3 that creates, changes or deletes data (FR3.7).
- **Breaking changes need the person's approval first.** These include, but are not limited to:
  - renaming or removing a field;
  - changing a type or a status code;
  - narrowing an allowed value;
  - making a request field required;
  - adding a new `errors[].field` value;
  - changing an ordering or a tie-break;
  - changing rounding or the average format;
  - changing a length limit;
  - changing a shared message text;
  - changing the table in C3.

  Once approved, the provider and every consumer are updated in the same pull request. There is no `/v2` (Q1 = A), and the README test rule in ADR-005 applies.
- **`info.version`:**
  - the minor number goes up with each additive change, for example 1.0 to 1.1;
  - the major number goes up with each approved breaking change, for example 1.1 to 2.0;
  - the paths do not change.
- **The error shape (C5)** is changed only with the person's approval. Both apps and U1's ApiClient change in the same pull request.

## Known limits (version 1)

- **API mocks can drift (review R-10, accepted by the person):**
  - U1's tests use hand-written API mocks built from this file.
  - Nothing checks those mocks against the real answers of U2 and U3, except the manual end-to-end check in US4.1.
  - That manual check is the guard for version 1, and no shared response examples are added.

## Open questions

| Contract | Question | Blocks |
|----------|----------|--------|
| None | No contract question is open; every point raised in this stage was answered (Q1 to Q4 = A). | None |
