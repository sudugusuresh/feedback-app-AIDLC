# Practices Discovery Evidence

> Lead `aidlc-pipeline-deploy-agent`, greenfield. Collaborators are off for
> this run (scope `classic`), so the lead worked alone: one lead draft (Step 2),
> the interview (Step 4), and this integration (Step 5). No support
> contribution files exist.

## Sources Inspected

| Source | What it showed |
|---|---|
| `aidlc/spaces/default/intents/261224-product-feedback-app/aidlc-state.md` | Project type Greenfield; scope `classic`; Test Strategy `Standard`; Depth `Standard`; Collaborators off; Construction Checkpoints enabled, unit-major, serial; `ci-pipeline` and all Operation stages skipped. |
| Person's request (state `**Project**` field) | ReactJS UI, FastAPI submission and analytics APIs, MySQL single feedback table; exactly 3 units, build order Unit 2, Unit 3, Unit 1; API contracts agreed before the UI; `.env` for MySQL details, never hardcoded, not committed; ask for MySQL details when needed; CORS; automated tests per unit; local run steps. Out of scope: login, roles, edit/delete, cloud deployment. |
| `aidlc/spaces/default/memory/team.md` | All five practice sections hold only HTML-comment placeholders: empty per `rules-reading.md` section 1. No re-run baseline. |
| `aidlc/spaces/default/memory/project.md` | Empty template; no project-level practices or rules. |
| `aidlc/spaces/default/memory/org.md` (five sections) | Used as suggested defaults: trunk-based, squash-merge to `main`, PR-first; skeleton per scope; test-after with no floor for `classic`; deploy-on-merge to staging; Prettier/Black + ESLint/Ruff. |
| `.claude/scopes/aidlc-classic.md` | `skeleton: off`. |
| Git (`git rev-parse HEAD`, `git log`, `git ls-files`) | One commit `61a4f72` "Initial commit" on `main`; remote `https://github.com/sudugusuresh/feedback-app-AIDLC.git`. Tracked files are only the AI-DLC shell. No application code, no CI configuration, no linter/formatter config, no `README.md`. |
| `.gitignore` | Contains no `.env` entry today. |
| `practices-discovery-questions.md` | Completed interview, Q1-Q7, every answer A. |

## Lead Inferences (Step 2)

- **Way of Working**: the `org.md` default (trunk-based, squash, `main`) fits a
  single-repo greenfield project with three sequential units.
- **Walking Skeleton**: `classic` sets `skeleton: off`, and the person's fixed
  build order (APIs first, UI last) does not fit building a thin slice first.
- **Testing Posture**: the request asks for tests per unit without naming a
  test-first method; the `classic` default is test-after with no floor.
- **Deployment**: cloud deployment is out of scope, so the `org.md`
  staging/production default was replaced with local-only running.
- **Code Style**: `org.md` per-language defaults; no repo config overrides them.
- **Discovered rules**: only constraints the person stated were recorded.
  Out-of-scope features (login, roles, edit/delete, cloud deployment) are left
  to requirements-analysis rather than promoted as permanent project rules.

## Interview Decisions (Step 4)

| Question | Answer | Applied to |
|---|---|---|
| Q1. How should changes reach `main`? | A. By pull request on GitHub; one short-lived branch per unit, squash-merged | Way of Working: `- **Changes reach main**: by pull request` |
| Q2. Build a thin end-to-end slice first? | A. No; keep build order Unit 2, Unit 3, Unit 1 | Walking Skeleton: none |
| Q3. How should everything run locally? | A. Python venv + uvicorn for the APIs, npm for React, the person's own MySQL server; no Docker | Deployment |
| Q4. When should tests be written? | A. Test-after | Testing Posture: `Methodology: test-after` |
| Q5. Minimum coverage level? | A. No floor; coverage reported only | Testing Posture |
| Q6. Database for API tests? | A. A separate MySQL test database configured through its own `.env` values | Testing Posture |
| Q7. Formatting, linting and language? | A. Python Black + Ruff; React in JavaScript with Prettier + ESLint; tests with Vitest + React Testing Library | Code Style, Testing Posture |

Not asked in the interview and kept from the lead draft as low-risk
conventions: a committed `.env.example` with placeholder names, an idempotent
schema script instead of a migration framework, CORS origin set from
configuration, no end-to-end browser tests, no pre-commit hook. Any of these
can be changed at the affirmation gate.

## Remaining Uncertainty

- `.gitignore` does not exclude `.env` today. Construction (code generation for
  the first unit, Unit 2) must add a `.env` entry so the rule "NEVER commit a
  `.env` file" is enforced rather than relying on care.
- Whether Units 2 and 3 ship as one FastAPI app (two routers) or two separate
  FastAPI services is left to Units Generation. It changes the number of
  `uvicorn` processes in the run steps and where CORS is configured.
- With no CI, "lint or test failure blocks the merge" depends on running the
  checks locally before each pull request is merged.
