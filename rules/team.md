# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working

We work trunk-based in a single repository that holds all three units (the
submission API, the analytics API and the React UI).

- **Integration branch**: main
- **Changes reach main**: by pull request
- Each unit of work is built on its own short-lived branch cut from `main` and
  squash-merged back into `main` through a GitHub pull request, as one commit
  named by the Bolt slug, so `main` history maps 1:1 to the delivery plan.
- A commit the person asks for goes on the branch they are on; AI-DLC creates
  branches only for its Construction worktrees.
- The repository keeps three top-level folders, `submission-api/`,
  `analytics-api/` and `frontend/`, plus `shared/` for the table definition
  and the shared example files (decided at Units Generation). Units 2 and 3
  are two separate FastAPI apps, each with its own `pyproject.toml`, virtual
  environment, port, settings, error handling and CORS (ADR-003).
- There is no CI pipeline; formatting, linting and tests run locally before
  each pull request is merged.

## Walking Skeleton

We do not build a walking skeleton first.

- We keep the person's build order: Unit 2 (submission API), then Unit 3
  (analytics API), then Unit 1 (React UI), with the API contracts agreed before
  the UI is built.
- This matches the `classic` scope (`skeleton: off`): there is no bootstrap
  checkpoint, and the Construction choice (continue automatically or review
  each checkpoint) is offered at Construction entry.

## Testing Posture

We write automated tests for every unit, after implementing each testable layer.

- **Methodology**: test-after
- **Ordering**: Implement each applicable testable layer of a unit first, then write and run that layer's tests before the unit is considered done.
- **Methodology evidence**: The person chose test-after in the interview (Q4, answer A), which is also the `org.md` default for the `classic` scope; the request asks for automated tests for each unit without naming a test-first method.
- Test strategy is `Standard`; it sets test volume and types.
- No coverage floor: coverage is measured and reported (pytest-cov for the
  APIs, Vitest coverage for the UI) but never fails a build (Q5).
- APIs (Units 2 and 3): `pytest` with FastAPI's `TestClient`, covering valid
  submissions, missing, blank and invalid fields, and empty-data analytics
  responses.
- API tests run against a separate MySQL test database, configured through its
  own `.env` values and never the development database (Q6).
- UI (Unit 1): Vitest with React Testing Library; component tests mock the
  backend API calls (Q7).
- Every unit's existing tests stay green before its pull request merges.

## Guard Policy

<!-- Affirmed by the team. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless project.md or the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

We do not deploy this application to any cloud or shared environment; it runs
on a local machine only.

- Cloud deployment is out of scope, so the `org.md` default (deploy on merge to
  staging, manually approved production) does not apply.
- Local run uses plain tools (Q3): a Python virtual environment running
  `uvicorn` for each of the two FastAPI apps, `npm` for the React app, and the
  person's own MySQL server. No Docker.
- A root `README.md` documents setup and run steps for MySQL, the APIs and the
  React app, plus how to run each unit's tests.
- MySQL connection details live in a `.env` file that is never committed; a
  committed `.env.example` lists the variable names with placeholder values.
  The React app reads one base URL for each API from its own environment
  variables.
- CORS on each FastAPI app allows the local frontend origin, set from
  configuration rather than a wildcard.
- The submission API owns the feedback table schema and creates it with an
  idempotent schema script; no migration framework is used.
- "Released" means a unit merged into `main` whose tests pass locally and whose
  documented run steps work.

## Code Style

We defer to linter and formatter configuration committed in the repository (Q7).

- Python (Units 2 and 3): Black for formatting and Ruff for linting, configured
  in `pyproject.toml`; snake_case naming; type hints on public functions;
  Pydantic models for request and response bodies.
- React (Unit 1): JavaScript (not TypeScript), Prettier for formatting and
  ESLint with the React and React Hooks plugins for linting, configured at the
  frontend root; camelCase for variables and functions, PascalCase for
  components.
- With no CI, the formatter and linter run locally before each pull request is
  merged; a failure blocks the merge.
- No project-wide naming or rename rules beyond these language idioms.
## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
