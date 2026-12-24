# Practices Discovery Questions

These questions settle how this project is built, tested, run and styled. The suggested answers come from AI-DLC's defaults, adjusted for what you have already said (local run only, tests for each unit, credentials in an uncommitted `.env`). Fill in each `[Answer]:` with a letter, or with your own words for X.

## Q1. [Release engineer] How should changes reach the `main` branch?
Your repository is `https://github.com/sudugusuresh/feedback-app-AIDLC` on branch `main`. Each unit of work is built on its own short-lived branch and then combined into `main` as one squashed commit.

A. By pull request on GitHub (recommended: gives a review point for each unit)
B. By pushing directly to `main` (simpler if you work alone)
X. Other (please specify)

[Answer]: A

## Q2. [Release engineer] Build a thin end-to-end slice first? A walking skeleton is a minimal version that runs the whole way through, built first to prove the pieces connect before the real features go in.
You asked for the order Unit 2 (submission API), then Unit 3 (analytics API), then Unit 1 (React UI), with the API contracts agreed before the UI.

A. No, keep your build order: Unit 2, Unit 3, Unit 1 (recommended)
B. Yes, build a minimal end-to-end slice through all three units first
X. Other (please specify)

[Answer]: A

## Q3. [Release engineer] How should everything run on a local machine?
Cloud deployment is out of scope, so "deployment" means the run steps in the README.

A. Plain local tools: a Python virtual environment running uvicorn for the APIs, npm for the React app, and your own MySQL server (recommended)
B. Same as A, but with a Docker Compose file that starts only MySQL
C. Docker Compose for everything (MySQL, APIs and React app)
X. Other (please specify)

[Answer]: A

## Q4. [Quality engineer] When should tests be written?
This decides whether tests come before or after the code in each unit.

A. After each layer is implemented: write the code, then write and run its tests (test-after, recommended)
B. Before the code: write a failing test first, then the code that passes it (TDD)
X. Other (please specify)

[Answer]: A

## Q5. [Quality engineer] Should there be a minimum test coverage level?
The `classic` workflow sets no floor by default; coverage would still be reported.

A. No floor; report coverage only (recommended)
B. At least 80% line coverage for each unit, and the build fails below it
X. Other (please specify)

[Answer]: A

## Q6. [Quality engineer] What database should the API tests run against?
The APIs use MySQL in real use. Tests against MySQL are more faithful; SQLite needs no server but behaves differently (for example in case handling and grouping).

A. A separate MySQL test database, configured through its own `.env` values (recommended)
B. An in-memory SQLite database, so the tests need no MySQL server
X. Other (please specify)

[Answer]: A

## Q7. [Developer] Which formatting, linting and language choices should the code follow?
There is no CI pipeline, so these checks run locally before each merge.

A. Python: Black + Ruff. React: JavaScript with Prettier + ESLint; tests with Vitest + React Testing Library (recommended)
B. Same as A, but write the React app in TypeScript
X. Other (please specify)

[Answer]: A
