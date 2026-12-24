# Monitoring Design: u3-analytics-api

**Inputs:** `nfr-design/observability-design.md` (NFR9.10 to NFR9.14) and team practices (local run only).

The app runs in the person's terminal, so monitoring is the terminal log. There is no hosted monitoring.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|--------|--------|-----------|----------------|
| 503 lines | ERROR log lines with `-> 503` | any | MySQL is down or slow, so the dashboard shows "could not load" |
| 500 lines | ERROR log lines with `-> 500` | any | a bug or a missing table |
| Response time | the pytest timing tests (`tests/test_timing.py`) | 1 s or more fails the test | NFR6.1 |

## Alerts

| Alert | Condition | Severity | Routes to |
|-------|-----------|----------|-----------|
| none | — | — | The person watches the terminal. A tool that is not hosted has no alerting. |

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|-----|------------|--------------------|
| Call time with 10,000 rows | under 1 s per call | each test run |
| Time to a 503 for each single failure | under 9 s | each test run |

There is no availability SLO: the app runs only when the person starts it.

## Logs & Tracing

- **Log output:** console only, through the `analytics_api` logger. The level comes from `LOG_LEVEL`, which defaults to `INFO`. The uvicorn access log stays on.
- **Log content:** error lines carry only the method, the path, the status, the error class and the MySQL code. They never carry a message text, connection detail or email (NFR1.4).
- **Not provided:** there is no log file, no log aggregation, no tracing and no dashboard.
