# Scalability Requirements: u3-analytics-api

**Inputs:**
- `inception/requirements-analysis/requirements.md`: NFR6, A4, A5 and A7;
- team practices (Deployment: local machine only);
- `construction/u3-analytics-api/functional-design/functional-spec.md` (WF1 to WF3, Accepted limits);
- answers in `nfr-requirements-questions.md`: Q2 = A, one connection per request (changed from B at the approval gate).

**Context:** one person runs the app on their own machine. The dashboard makes three calls when it opens and one each time the filter changes (FR4.6, A4). Nothing is hosted, and version 1 plans no growth beyond local use.

## Load projection

| Measure | Version 1 target | Source |
|---------|------------------|--------|
| Rows in `feedback` | up to 10,000 | NFR6 |
| Concurrent requests | a handful (one dashboard: 3 at once on load) | FR4.6, A4 |
| Instances of the app | one uvicorn process, one worker | team practices (local run) |

## Requirements

| ID | Requirement | Verified by |
|----|-------------|-------------|
| NFR6.7 | The app runs as one uvicorn process with one worker. Endpoints are plain `def` routes, so FastAPI runs each one in its worker thread pool, and a slow query never blocks the other calls (person's instruction: plain `def` routes). | Code review |
| NFR6.8 | Connections are never shared between requests. Each request opens its own connection and closes it before the answer is sent (NFR6.5). So the number of open connections equals the number of requests running at that moment. That is a handful at local scale, far below MySQL's default connection limit. | Code review; test that the connection is closed after a success and after a failure |
| NFR6.9 | The app keeps no data between requests. There is no in-memory cache of rows or answers, so every call reflects the table at that moment. | Code review; test: insert a row, call again, see it |

## Growth and capacity

- **Data growth:** the time per call grows with the table. Above 10,000 rows no target is set (A7). The way to grow is to add indexes on `rating` and `created_at` in `shared/schema.sql`, which Unit 2 owns. That is recorded for later and not done in this unit.
- **More users:** hosting the app is out of scope. Before it could be hosted, it would need:
  - a login;
  - a read-only database account;
  - rate limits;
  - possibly connection reuse.

  See security-requirements.md.
- **Scaling triggers:** none for version 1.
