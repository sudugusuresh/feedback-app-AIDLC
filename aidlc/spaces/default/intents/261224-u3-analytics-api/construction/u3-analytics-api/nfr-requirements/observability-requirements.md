# Observability Requirements: u3-analytics-api

**Inputs:**
- `inception/requirements-analysis/requirements.md`: NFR1 and NFR9;
- team practices (local run, no hosted monitoring);
- `construction/u3-analytics-api/functional-design/rules.md` (BR5.6) and `functional-spec.md` (WF5 5);
- the person's instruction to log only the error type and the MySQL error code;
- answers in `nfr-requirements-questions.md`: Q4 = A (access log kept).

**Context:** the app runs in a terminal on the person's machine. Its log goes to the terminal, with no log files, dashboards, alerts or tracing, matching Unit 2.

## Requirements

| ID | Requirement | Verified by |
|----|-------------|-------------|
| NFR9.10 | Every 500 and 503 writes one log line with the method, the path, the status, the error type and the MySQL error code when there is one. It never writes the error's message text, statement text or any connection detail (person's instruction, NFR1.4). | Captured-log test on a 500 and a 503 |
| NFR9.11 | Every 4xx answer (400, 404, 405) writes one log line with the method, the path and the status, as in Unit 2. | Captured-log test on a 400 |
| NFR9.12 | uvicorn's per-request access log stays on (Q4 = A, NFR1.5). | README sample |
| NFR9.13 | A refused start works the same way as in Unit 2. The settings load when the app module is imported, so uvicorn may show a Python traceback. A refused start happens when a setting is missing or invalid, including `LOG_LEVEL` and a bad `CORS_ORIGINS`. In every case: <ul><li>the last line of the output names the setting and what is wrong with it (for example `SettingsError: Setting CORS_ORIGINS must not contain *.`);</li><li>no line, the traceback included, shows the setting's value;</li><li>the process exits with a non-zero code (BR6.1, BR6.2).</li></ul> The settings error is raised in a way that keeps the setting's value out of the traceback's chained exceptions and shown variables. | Start tests run the app in a subprocess with a bad setting and a known secret-like value. They check that the last line names the setting, that the exit code is not zero, and that the value appears nowhere in the output. |
| NFR9.14 | Logging uses Python's `logging` with one named logger for the app, `analytics_api`. Its level comes from the optional `LOG_LEVEL` setting, which works the same way as in Unit 2: <ul><li>An empty or missing value means `INFO`.</li><li>The value is trimmed and not case-sensitive, so `debug` means `DEBUG`.</li><li>The allowed values are `CRITICAL`, `ERROR`, `WARNING`, `INFO` and `DEBUG`.</li><li>Any other value stops the app at start, with a message that names the setting and lists the allowed values (WF6 settings table).</li></ul> | Start tests: no value means `INFO`, `debug` is accepted, and `LOUD` is refused |

## Health and error signals

| Signal | How it is seen |
|--------|----------------|
| The app is up | Any analytics call answers (no separate health endpoint: C2 lists exactly three paths, and anything else answers 404). |
| The database is reachable | `GET /api/analytics/overall` answers 200 rather than 503. |
| Error rate | The count of 500 and 503 lines in the terminal log. |

## Not required

- Metrics, tracing, alerting and SLO dashboards: the app is not hosted (team practices). If it is hosted later, the health and error signals above are where to start.
