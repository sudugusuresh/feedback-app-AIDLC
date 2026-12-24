# Contract Design: Questions

**Already settled, so not asked again:**
- **Boundaries:**
  - U1 to U2 is a synchronous HTTP/JSON call, owned by U2.
  - U1 to U3 is a synchronous HTTP/JSON call, owned by U3.
  - U3 to U2 is the shared `feedback` table defined in `shared/schema.sql`, owned by U2.
  - U1 to U2 also shares the test data in `shared/examples/`, owned by U2.
- **Public API:** there is none beyond these. Both APIs are local only, need no login, and allow only the React origin through CORS.
- **Timeout and retry:** the UI waits 10 seconds (D4). Nothing retries automatically; the person uses Try again, and a double save is accepted (A9).
- **List item shape:** id, product, rating, comment, created_at. Never email.
- **Dates:** `created_at` is returned in ISO 8601 with `Z`.

The questions below cover what is still open: the paths, the status codes, the error shape, and how averages are written.

## Question 1: Endpoint paths and versioning

What should the endpoint paths look like?

A) An `/api` prefix with no version:
   - U2: `POST /api/feedback`
   - U3: `GET /api/analytics/products`, `GET /api/analytics/overall`, `GET /api/analytics/feedback?filter=recent|high|low`

   A breaking change needs your approval and updates the provider and U1 in the same pull request.
B) The same paths with a version, such as `/api/v1/feedback` and `/api/v1/analytics/products`; a breaking change adds `/api/v2`
C) No prefix: `POST /feedback`, `GET /products`, `GET /overall`, `GET /feedback?filter=...`
X. Other (please specify)

[Answer]: A

## Question 2: Status codes

Which status codes should the APIs use?

A) 201 for a saved feedback. 422 for any invalid field, including a body that is empty or not JSON. 400 for an unknown filter. 404 and 405 as usual. 503 when MySQL cannot be reached. 500 for anything unexpected.
B) 200 for a saved feedback. 400 for every invalid request (fields or filter). 404, 405 and 500 as usual. 500 also when MySQL cannot be reached.
X. Other (please specify)

[Answer]: A

## Question 3: Error shape (used by both APIs)

What shape should every 4xx and 5xx answer have?

A) `{"message": "<summary>", "errors": [{"field": "email", "message": "Enter an email address like name@example.com."}]}`. `errors` is an empty list when no form field is at fault, and each `field` is one of `product`, `email`, `comment` or `rating`.
B) FastAPI's own `{"detail": ...}` shape, with `detail` as text for general errors and as a list of `{"loc", "msg", "type"}` objects for field errors
X. Other (please specify)

[Answer]: A

## Question 4: How averages are written

How should averages appear in the JSON?

A) As text with exactly one decimal, such as `"4.0"` and `"3.8"`. The UI shows it as given, and decimal-to-binary rounding cannot creep in.
B) As a JSON number such as `4.0` or `3.8`. JavaScript reads `4.0` as `4`, so the UI must format it to one decimal itself.
X. Other (please specify)

[Answer]: A
