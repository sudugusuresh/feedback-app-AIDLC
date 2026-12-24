# Infrastructure Specification: u3-analytics-api

**Inputs:**
- `nfr-design/` (all six files);
- `inception/domain-design/components.md`;
- `functional-design/functional-spec.md` (WF6, the settings this unit reads; WF7, test-run safety);
- `inception/contract-design/contract-summary.md` (C2, C3);
- team practices (`team.md`: Deployment);
- `infrastructure-design-questions.md` (no questions; every point was already settled).

The app runs only on the person's machine. There is no cloud, AWS account, container or IaC (team Deployment).

## Deployment

| Facet | Choice | Rationale |
|-------|--------|-----------|
| Compute model | One uvicorn process with one worker, in a Python 3.12+ virtual environment in `analytics-api/`: `uvicorn app.main:app --host 127.0.0.1 --port 8001` | Team Deployment; NFR6.7. Plain `def` routes run in the thread pool. |
| Networking | Listens only on the loopback address `127.0.0.1:8001`. CORS allows only the origins in `CORS_ORIGINS` (by default the React dev server, for example `http://localhost:3000`). MySQL is reached on the same machine. | NFR1.6, NFR2.1. The app has no login and uses an admin database account, so it must not be reachable from the network. |
| Storage | None of its own. The app reads the `feedback` table, which Unit 2 owns. It writes no files. | BR5.1, NFR6.9 |
| Configuration | `analytics-api/.env`, never committed and excluded by `.gitignore`. `analytics-api/.env.example` is committed, with placeholders and the host `127.0.0.1`. The real MySQL details are asked of the person at Code Generation. | NFR1.1, NFR1.2, project rules |
| Environments | `dev`: the person's main database, used by the running app. `test`: this unit's own database, whose name ends in `_test` and which is separate from Unit 2's, used only by pytest. There is no staging or production. | NFR4.4; team Deployment |
| IaC | None. Setup is the README's steps, and the test table is built from `shared/schema.sql` by `tests/conftest.py`. | Local tool; `shared/` is only read (NFR1.7) |
| Sizing | Up to 10,000 rows. Under 1 s per call on a developer machine. At most 40 connections at once, one per request in flight. | NFR6.1, NFR6.8 |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---------|------|---------------|-------|
| MySQL 8.0.16+ (the person's own server) | database | <ul><li>`utf8mb4`;</li><li>the `feedback` table from `shared/schema.sql`;</li><li>connect 5 s, read 3 s, write 3 s;</li><li>`SET SESSION lock_wait_timeout = 2, innodb_lock_wait_timeout = 2`;</li><li>`autocommit=True`;</li><li>one connection per request.</li></ul> | <ul><li>The app sends only `SELECT` statements.</li><li>There is no pool and no long-lived connection, so the app starts without MySQL and recovers on its own (NFR9.1, NFR9.7).</li><li>The host is given as `127.0.0.1` so that the 5 s connect limit covers a single address (NFR6.6).</li></ul> |
| Cache, queue, search, CDN, DNS, load balancer | — | none | Not needed for a local single-user tool. |

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|-----------------|------------|----------------|-----------------|
| MySQL server and the `feedback` table | u2-submission-api | u3-analytics-api | U3 only reads. The code keeps it read-only, and a test proves it (NFR3.4). |
| MySQL admin account | the person (shared by U2 and U3) | u3-analytics-api | Version 1 accepts this as a risk. A `SELECT`-only user is needed before hosting. |
| `shared/schema.sql` | u2-submission-api | u3-analytics-api (tests only) | Read only, never edited by U3 (NFR1.7). |
| Port numbers | — | U2 on 8000, U3 on 8001 | Separate apps (ADR-003). |
