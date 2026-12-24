# CI/CD Pipeline: u3-analytics-api

**Inputs:**
- team practices (`team.md`: Way of Working, Testing Posture, Code Style, Deployment);
- `nfr-design/logical-components.md` (Build, test and run files).

There is no CI server. The "pipeline" is the set of local checks that must pass before the pull request is merged into `main` (team Way of Working).

## Stages and gates

| Stage | Command (run in `analytics-api/` with the virtual environment active) | Gate |
|-------|------------------------------------------------------------------------|------|
| 1. Install | `pip install -r requirements.txt` | Installs the versions pinned to match Unit 2 (NFR4.5) |
| 2. Format | `black --check .` | Must pass (NFR10.1) |
| 3. Lint | `ruff check .` | Must pass (NFR10.1) |
| 4. Test | `pytest --cov=app` | Every test must pass. Coverage is reported with no minimum (NFR4.1 to NFR4.3, NFR4.6). The tests need this unit's own `_test` database, and they stop before touching any table if the guard fails (NFR4.4). |
| 5. Secrets check | `git check-ignore analytics-api/.env` succeeds, and `git status` shows no `.env` | Must pass (NFR1.2) |
| 6. Shared folder check | `git diff main -- shared/` is empty | Must pass (NFR1.7) |
| 7. Pull request | Branch `u3-analytics-api`, squash-merged into `main` as one commit named by the Bolt slug | Merged only after stages 2 to 6 pass (team Way of Working) |

## Deployment, rollback and promotion

- **Deployment:** after the merge, the person runs the README's start command. There is no environment promotion.
- **Rollback:** revert the squash commit on `main`. The unit stores no data and changes no schema, so a rollback needs no data step.
- **Secrets:** no secret is ever in git. Each person keeps their own `analytics-api/.env`.
