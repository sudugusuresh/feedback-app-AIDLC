# Infrastructure Specification: u2-submission-api

**Inputs:**
- `nfr-design/performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md` and `logical-components.md`;
- `inception/domain-design/components.md`;
- `functional-design/functional-spec.md` (W2, W3);
- `inception/contract-design/contract-summary.md` (C3 and its access rules);
- team practices (Deployment) and `infrastructure-design-questions.md`, which had no open questions.

The app runs only on the developer's own machine. No cloud resources, accounts or infrastructure-as-code are involved.

**Package name (R-04):** the Python package is `app` (`submission-api/app/`, decided at NFR Design). It replaces the name `feedback_submission` in `unit-of-work.md`. The schema command is therefore `python -m app.create_schema`, the server is `uvicorn app.main:app`, and coverage is measured with `--cov=app`.

## Deployment

| Facet | Choice | Rationale |
|-------|--------|-----------|
| Compute model | One local Python process: `uvicorn app.main:app --host 127.0.0.1 --port 8000`. It has one worker and keeps no state between requests, and it runs from `submission-api/` inside its virtual environment. | Team Deployment: plain tools, no Docker (scalability-design.md, NFR6.6). |
| Request handling | Each request opens its own database connection and closes it when the request ends. There is no pool and no long-lived connection, so the app starts without MySQL and recovers by itself when MySQL comes back. | reliability-design.md (NFR6.5, NFR9.3) |
| Runtime | Python 3.12+ in a virtual environment at `submission-api/.venv`, which is not committed. Packages come from `pip install -r requirements.txt`, in which every package is pinned. | tech-stack-decisions.md (NFR4.5) |
| Networking | Bound to the loopback address only (`127.0.0.1:8000`). The React app on `http://localhost:3000` calls it through the browser, as CORS allows. MySQL is reached at the host and port in `.env`. | security-design.md (NFR1.6, NFR2.1) |
| Storage | The person's own MySQL 8.0.16+ server with `utf8mb4`. `created_at` is stored in UTC in a `DATETIME(6)` column. The app itself stores nothing on disk. | Contract C3; NFR8.1 |
| Environments | A development database and U2's own test database, whose name must end in `_test`. U2 and U3 must use the **same development database** but **separate test databases** (R-06). There is no staging or production. | Team Testing Posture (Q6); contract C3; NFR4.4 |
| Provisioning | A README SQL script creates the databases. It uses placeholder names such as `<dev_database>`, `<u2_test_database>` and `<u3_test_database>`, which the person replaces with their own (R-05, NFR1.1). `python -m app.create_schema` creates the table from `shared/schema.sql` and is safe to run again. No infrastructure-as-code is used. | Team Deployment; BR6.1 |
| Configuration | `submission-api/.env` is excluded by the root `.gitignore`, which is the first file created in Code Generation. A committed `submission-api/.env.example` lists the settings with placeholder values. It also says that `MYSQL_DATABASE` must equal U3's, and that `MYSQL_TEST_DATABASE` must differ from U3's. | Project rules; NFR1.1, NFR1.2; R-06 |
| Sizing | A developer laptop, with up to 10,000 rows | NFR6.1, NFR6.4 |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---------|------|---------------|-------|
| MySQL 8.0.16+ | Database | The `feedback` table from `shared/schema.sql`: `utf8mb4`, an index on `product_key`, and `created_at` as `DATETIME(6)`. Each connection opens with `connect_timeout=5`, `read_timeout=3`, `write_timeout=3`, `autocommit=True`, and session lock waits of 2 s. | One admin account named by the person, used by U2, U3, both test suites and the create-schema command (contract C3). The real details are asked of the person in Code Generation. |
| Cache, queue, search, CDN, DNS, load balancer | none | none | Not needed for a local, write-only API (performance-design.md, scalability-design.md). |

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|-----------------|------------|----------------|-----------------|
| MySQL `feedback` table in the development database, and `shared/schema.sql` | u2-submission-api | u3-analytics-api (reads) | U2 only inserts. U3 runs only `SELECT` (contract C3). Both apps' `.env` files must name the **same** development database (R-06). If they don't, U3 silently shows an empty dashboard. The README and both `.env.example` files say this. |
| Test databases | each API its own | none | U2 and U3 use **separate** `_test` databases, so one suite's drop and recreate never disturbs the other's run (R-06). |
| `shared/examples/` and its `README.md` | u2-submission-api | u1-frontend-ui (tests) | Both test suites load the four `.json` files by name and follow the README table (contract C4). |
| MySQL server and admin account | the person | U2, U3 | Each app keeps its own `.env`. |
