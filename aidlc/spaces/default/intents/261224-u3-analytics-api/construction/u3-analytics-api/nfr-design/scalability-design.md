# Scalability Design: u3-analytics-api

**Inputs:**
- `nfr-requirements/scalability-requirements.md` (NFR6.7 to NFR6.9);
- `nfr-requirements/performance-requirements.md` (NFR6.5);
- `nfr-requirements/tech-stack-decisions.md`.

## Design

| Concern | Design | Requirement |
|---------|--------|-------------|
| Process model | One uvicorn process with one worker: `uvicorn app.main:app --host 127.0.0.1 --port 8001`. The routes are plain `def`, so FastAPI runs each one in its thread pool, which has 40 threads by default. The dashboard's three calls on load therefore run side by side. | NFR6.7 |
| Connections | Each request opens its own connection inside its own thread and closes it in `finally`. Connections are never shared or kept. The number of connections open at once equals the number of requests in flight, and is never more than 40. | NFR6.8 |
| State | The process keeps nothing between requests except the immutable `Settings` and the logger. There is no cache. | NFR6.9 |
| Data growth | Version 1 has no target above 10,000 rows. The next step, owned by Unit 2, would be indexes on `rating` and `created_at`, plus grouping the products in SQL. | A7 |
| Hosting | Out of scope. Before the app is hosted, it needs a login, a `SELECT`-only user and a Host check (security-design.md). | — |

There is no auto-scaling, load balancing or partitioning: the app runs only on the person's machine.
