# Scalability Design: u2-submission-api

**Inputs:** `nfr-requirements/scalability-requirements.md` (NFR6.4 to NFR6.6), `performance-requirements.md`; `functional-design/functional-spec.md` (W1).

| Concern | Design |
|---------|--------|
| Data volume (NFR6.4) | One row per submission, no limit, no archiving. The insert uses only the primary key and the `product_key` index, so its cost barely grows with the row count. Tested at 10,000 rows (NFR6.1). |
| Concurrency (NFR6.5) | Each request opens its own connection and runs one autocommitted `INSERT`; no module keeps state between requests. FastAPI's thread pool runs parallel requests. MySQL's auto-increment gives every row its own `id`. Test: 5 POSTs in parallel threads produce exactly 5 new rows. |
| Process model (NFR6.6) | One uvicorn process, one worker, on 127.0.0.1:8000. The app is stateless, so more workers would need no code change. |

**Scaling triggers:** none. Hosting is out of scope; before it, a limited MySQL user and a connection pool would be reviewed.
