# Observability Requirements: u2-submission-api

**Inputs:** `inception/requirements-analysis/requirements.md` (NFR1, NFR9); `construction/u2-submission-api/functional-design/rules.md` (BR5.3) and `functional-spec.md`; the "Settled without a question" list in `nfr-requirements-questions.md`.

There are no dashboards, alerts, metrics or tracing: the app runs locally and is watched in its console. Logs are for the developer debugging a failure.

| ID | Requirement | Target |
|----|-------------|--------|
| NFR9.4 | Each 500 or 503 writes one log line with the request path, the error type and the MySQL error code when there is one (BR5.3). The database's message text is never logged, because some MySQL messages quote the submitted value. The code is enough to tell a wrong password (1045) from a missing table (1146). | Tests capture the line for a missing table, a closed local port and a wrong password, and check it holds the type and code and no message text |
| NFR1.5 | Log lines never include a password or other connection secret, or the submitted email, product or comment. A 4xx is logged at most as method, path and status. | Test checks captured logs after a submission with a known email |
| NFR9.7 | Logs are plain text on the console. The level is set by a `.env` setting, default `INFO`. | README documents the setting |
| NFR9.8 | Startup logs the configured CORS origins, never connection details. The host and port are shown by uvicorn's own start line (127.0.0.1:8000, NFR1.6). | Manual check in README run steps |

**Health check:** none is added; the contract has no such endpoint (C1). A developer checks the app with the README's example POST.
