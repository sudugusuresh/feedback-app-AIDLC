# Infrastructure Design Questions: u3-analytics-api

**Inputs:**
- `nfr-design/` (all six files);
- `inception/domain-design/components.md`;
- `functional-design/functional-spec.md`;
- `inception/contract-design/contract-summary.md`;
- team practices (`team.md`: Deployment, Way of Working, Testing Posture);
- the person's instructions for this unit.

This stage has no questions. The team's affirmed practices, the person's instructions and the approved NFR Design already decide every infrastructure point for this unit.

## Settled without a question

- **Where it runs:** only on the developer's own machine. There is no cloud, shared environment or AWS account, so cloud deployment is out of scope (team Deployment).
- **How it runs:**
  - a Python 3.12+ virtual environment in `analytics-api/`;
  - dependencies installed with `pip install -r requirements.txt`, using the same pinned versions as Unit 2;
  - the app started with `uvicorn app.main:app --host 127.0.0.1 --port 8001`;
  - no Docker (team Deployment, NFR1.6).
- **Database:**
  - the person's own MySQL 8.0.16+ server, and the `feedback` table that Unit 2 owns and creates from `shared/schema.sql`;
  - this unit needs its own `_test` database, separate from Unit 2's, and the README says so;
  - this unit never creates or changes the main table, and it reads `shared/schema.sql` only to build its test table.
- **Configuration:**
  - settings live in `analytics-api/.env`, which is never committed;
  - `.env.example` lists the settings from security-design.md, with placeholders, and uses `127.0.0.1` as the host;
  - the real MySQL details are asked of the person at Code Generation (project rule).
- **CI/CD:** there is no pipeline.
  - Before each pull request into `main`, Black, Ruff and pytest (with coverage reported) run locally, and a failure blocks the merge (team Way of Working and Code Style).
  - Each Bolt is squash-merged.
- **Monitoring:** console logs only, as observability-design.md describes. There are no metrics, alerts or dashboards.
