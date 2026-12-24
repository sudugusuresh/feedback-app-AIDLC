# Monitoring Design: u2-submission-api

**Inputs:** `nfr-design/observability-design.md` and `reliability-design.md`; `functional-design/functional-spec.md`; `inception/contract-design/contract-summary.md`.

This is a local tool watched in its console. Monitoring is the `submission_api` log described in observability-design.md, plus the test suite.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|--------|--------|-----------|----------------|
| None collected at runtime | none | none | No metrics system on a local machine. The performance targets (NFR6.1 to NFR6.3) are checked by pytest instead. |

## Alerts

| Alert | Condition | Severity | Routes to |
|-------|-----------|----------|-----------|
| None | none | none | The developer reads `ERROR` lines in the uvicorn console. |

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|-----|------------|--------------------|
| None | No SLO: there is no availability promise for a tool the developer starts by hand (reliability-requirements.md) | none |

## Logs & Tracing

| Item | Design |
|------|--------|
| Destination | The console uvicorn runs in. Nothing is written to files or collected centrally. |
| Format | Plain text: `%(asctime)s %(levelname)s %(name)s %(message)s` |
| Level | `LOG_LEVEL` in `.env`, default `INFO` |
| Error lines | One `ERROR` line for each 500 or 503: method, path, status, exception class and MySQL error code. Never the message text or any submitted values (NFR9.4, NFR1.4). |
| Start-up | The CORS origins in `main.py`; the host and port in uvicorn's own start line (NFR9.8) |
| Tracing and dashboards | None |
| Quick check (R-09) | The README's example `curl` POST with an empty JSON object `{}`, which should answer 422 with field errors and saves nothing. This shows the app is running. |
| Optional real check | A valid POST with the product `README test`, which should answer 201. The README then gives the SQL to remove it, `DELETE FROM feedback WHERE product = 'README test';`, so it never shows on U3's dashboard. |
