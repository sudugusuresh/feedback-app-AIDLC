# Infrastructure Design Questions: u2-submission-api

**Inputs:** `nfr-design/` (all six files), `inception/domain-design/components.md`, `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md`, team practices (`team.md`: Deployment, Way of Working, Testing Posture).

There are no questions for this stage: the team's affirmed practices and the approved NFR Design already decide every infrastructure point for this unit.

## Settled without a question

- **Where it runs:** only on the developer's own machine. There is no cloud, shared environment or AWS account, so cloud deployment is out of scope (team Deployment).
- **How it runs:** a Python 3.12+ virtual environment in `submission-api/`. Dependencies are installed with `pip install -r requirements.txt`, and the app starts with `uvicorn app.main:app --host 127.0.0.1 --port 8000`. No Docker is used (team Deployment, NFR1.6).
- **Database:** the person's own MySQL 8.0.16+ server, with one development database and one `_test` database, created by the README's SQL script. The table comes from `shared/schema.sql` through `create_schema.py` (contract C3).
- **Configuration:** `submission-api/.env`, which is never committed; `.env.example` lists the settings from security-design.md. The real MySQL details are asked of the person at Code Generation (project rule).
- **CI/CD:** there is no pipeline. Before each pull request into `main`, Black, Ruff and pytest (with coverage reported) run locally, and a failure blocks the merge (team Way of Working and Code Style). Each Bolt is squash-merged.
- **Monitoring:** console logs only, as observability-design.md describes. No metrics, alerts or dashboards.
