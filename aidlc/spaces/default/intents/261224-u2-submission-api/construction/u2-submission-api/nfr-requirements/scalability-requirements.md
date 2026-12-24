# Scalability Requirements: u2-submission-api

**Inputs:** `inception/requirements-analysis/requirements.md` (NFR6, A5, A7, Out of Scope: cloud deployment); `construction/u2-submission-api/functional-design/functional-spec.md` and `rules.md` (BR4.4: one connection per request, no uniqueness).

The app runs only on one developer's machine. No growth beyond that is planned, and scaling out is out of scope.

| ID | Requirement | Target |
|----|-------------|--------|
| NFR6.4 | Data volume | Correct and within NFR6.1 up to 10,000 rows. The table has no row limit, and no archiving is done (A6). |
| NFR6.5 | Concurrency | Several submissions at once (for example two browser tabs) each save exactly one row, with no lost or merged rows. Each request uses its own connection and its own single-row insert, with no shared state (BR4.4). Checked by a test that sends 5 POSTs in parallel threads and finds exactly 5 new rows. |
| NFR6.6 | Process model | One uvicorn process on 127.0.0.1 port 8000 (NFR1.6), with no worker pool or load balancer. Nothing in the design stops more processes later, because the app keeps no state between requests. |

**Scaling triggers:** none. Hosting the app anywhere is out of scope (requirements). Doing so would first need a limited MySQL user (security-requirements.md) and a review of these targets.
