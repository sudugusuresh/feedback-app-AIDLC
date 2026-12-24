# Observability Design: u2-submission-api

**Inputs:** `nfr-requirements/observability-requirements.md` (NFR1.5, NFR9.4, NFR9.7, NFR9.8) and `security-requirements.md` (NFR1.4); `functional-design/functional-spec.md` and `rules.md` (BR5.3).

## Logging

- **Set-up (R-06):** `main.py` configures logging once, when the app is built. It gives the `submission_api` logger its own console handler with the format `%(asctime)s %(levelname)s %(name)s %(message)s` and the level from `LOG_LEVEL` (default `INFO`) (NFR9.7). Because the logger has its own handler, uvicorn's logging set-up does not change it.
- **Who writes the error line:** the handlers in `errors.py` for `StorageUnavailable` and `StorageError`, and the error-catching middleware for unexpected errors. The storage exceptions carry the original exception's class name and MySQL error code (reliability-design.md). An unexpected error gives its own class name and no code.
- **500 and 503:** one `ERROR` line holding the method, the path, the answer status, the exception class name, and the MySQL error code when there is one. Example: `ERROR submission_api POST /api/feedback 503 OperationalError code=1045`. The exception's message text and stack trace are never logged, because MySQL messages can quote the submitted values (NFR9.4, NFR1.4).
- **4xx:** at most one `INFO` line with method, path and status (NFR1.5).
- **Start-up:** one `INFO` line listing the configured CORS origins. The host and port appear in uvicorn's own start line (NFR9.8). Connection settings are never logged.
- Request bodies, emails, products and comments are never logged anywhere.

## Not included

No metrics, tracing, correlation IDs, dashboards, alerts, SLOs or health endpoint: this is a local tool watched in its console, and the contract has no health endpoint (C1). A developer checks it with the README's example POST.

## Checks

| Requirement | Test |
|-------------|------|
| NFR9.4 | `caplog` captures the line for a missing table (1146), a closed local port (2003) and a wrong password (1045). Each line holds the class name and the code and none of the database's message text. |
| NFR1.5 | After a submission with a known email, product and comment, followed by a forced 500, none of those values appears in the captured log |
