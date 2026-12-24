# CI/CD Pipeline: u2-submission-api

**Inputs:**
- team practices (Way of Working, Testing Posture, Code Style, Deployment);
- `nfr-design/logical-components.md` and `security-design.md`;
- `functional-design/functional-spec.md` (W2 for schema changes, W4 for the test run);
- `inception/units-generation/unit-of-work.md`, which sets the shared-file test rule and plans `scripts/verify.sh` for Git Bash on Windows;
- `inception/contract-design/contract-summary.md` (C3, C4).

There is no CI server and no deployment (team Way of Working and Deployment). This file is the local pipeline: the checks that run on the developer's machine before a pull request merges into `main`.

## First file in Code Generation: `.gitignore` (R-01)

Before anything asks for MySQL details, Code Generation creates or updates the repository's root `.gitignore` with at least:

```
.env
**/.env
.venv/
**/.venv/
__pycache__/
.pytest_cache/
.coverage
```

Only then are the MySQL details asked for and written to `submission-api/.env` (project rules, NFR1.2).

## `scripts/verify.sh`: the whole pipeline in one command (R-02)

`scripts/verify.sh` runs from the repository root in Git Bash on Windows. It enters `submission-api/`, uses its virtual environment, and stops at the first failure with a non-zero exit status.

1. **Secrets check (R-01):**
   - It fails if any `.env` file is tracked by Git: `git ls-files` lists a path whose name is `.env`.
   - It fails if the `MYSQL_PASSWORD` value from `submission-api/.env` appears in any tracked file. It uses a fixed-string search over `git ls-files`, and skips this step when the value is empty.
   - The password is never printed. It is passed to the search on standard input, and the failure message names only the files that contain it.
2. **Format:** `black --check .`
3. **Lint:** `ruff check .`
4. **Tests with coverage:** `pytest --cov=app --cov-report=term`. These run against the `_test` database. The guard checks the name before anything is dropped.

The README lists what `verify.sh` needs on Windows: Git Bash, Python 3.12+, and the virtual environment created by the install steps (unit-of-work.md).

| Stage | Gate | Blocks the merge? |
|-------|------|-------------------|
| Install | `pip install -r requirements.txt` succeeds | yes |
| Secrets | No tracked `.env` file, and the password is in no tracked file | yes |
| Format | `black --check` passes | yes |
| Lint | `ruff check` passes | yes |
| Test | Every test passes, and the `_test` guard passed first | yes |
| Coverage | Reported in the pull request description | no (team: no floor) |
| README steps | Followed once by hand from a clean checkout before the pull request, and recorded in the pull request description | yes |

## Shared files (R-03)

The rule comes from `unit-of-work.md`:

| Change | Runs the tests of | Command |
|--------|-------------------|---------|
| `shared/examples/` | U2 and U1 | `scripts/verify.sh`, then in `frontend/`: `npm test` |
| `shared/schema.sql` | U2 and U3 | `scripts/verify.sh`, then in `analytics-api/`: `pytest` |

A unit that does not exist yet in `main` is skipped, and the pull request description says so. When U2 first merges, only U2's tests exist.

## Branching and merge

- Each Bolt is built on a short-lived branch cut from `main`.
- It merges through a GitHub pull request, squash-merged as one commit named by the Bolt slug (team Way of Working).
- The pull request description includes the output of `scripts/verify.sh`, the coverage figure, and confirmation that the README steps were followed by hand.

## "Release" and rollback

- **Released** means merged into `main` with `scripts/verify.sh` green and the README's run steps working (team Deployment).
- **Code-only rollback:** `git revert` of the squash commit. The schema command never drops or alters the table, so a revert that does not touch `shared/schema.sql` needs no database step.
- **Table change rollback (R-08):** reverting a change to `shared/schema.sql` needs a manual database step. `CREATE TABLE IF NOT EXISTS` leaves the existing table as it is. The developer must change the development table by hand, or drop and recreate it (functional-spec W2), which discards its rows. Export the rows first if they are needed. The test table is recreated automatically on the next test run.

## Secrets

- MySQL details live only in `submission-api/.env`, which is never committed (NFR1.1, NFR1.2).
- The secrets check in `scripts/verify.sh` guards every pull request.
- No secrets exist in any pipeline, because there is no pipeline server.
