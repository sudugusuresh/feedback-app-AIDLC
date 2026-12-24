# Units Generation: Questions

**Already settled, so not asked again:**
- Exactly three units:
  - Unit 2, the submission API;
  - Unit 3, the analytics API;
  - Unit 1, the React UI.
- Units 2 and 3 are two separate FastAPI apps, each with its own port, settings, error handling and CORS (ADR-003).
- Unit 2 owns `shared/schema.sql` and `shared/examples/` (ADR-002, ADR-005).
- Dependencies as you stated them: Unit 3 depends on Unit 2's table, and Unit 1 depends on Units 2 and 3.
- Everything runs locally only, with no Docker. One repository, with pull requests squash-merged into `main`.

The questions below cover what is still open: the folder layout, the Python project setup, the `.env` files, and the ports.

## Question 1: Folder layout

How should the repository be laid out?

A) `backend/submission_api/`, `backend/analytics_api/`, `frontend/`, with `shared/` at the root (matches the team practice of one backend folder and one frontend folder)
B) Three top-level folders, `submission-api/`, `analytics-api/` and `frontend/`, with `shared/` at the root
C) One Python project in `backend/` that holds both apps as two packages, plus `frontend/` and `shared/`
X. Other (please specify)

[Answer]: B

## Question 2: Python projects and virtual environments

How are the two Python apps set up?

A) Each app has its own `pyproject.toml` and its own virtual environment, so each can be installed, run and tested alone
B) One `pyproject.toml` and one virtual environment under `backend/` for both apps; each app is still its own package and imports nothing from the other
X. Other (please specify)

[Answer]: A

## Question 3: The .env files

Where do the settings live? Every `.env` file is uncommitted and has a committed `.env.example` beside it.

A) One `.env` per app: one for the submission API, one for the analytics API (which can then use a read-only MySQL user), and one for the React app
B) One shared `.env` at the backend root for both APIs (same MySQL user), plus one for the React app
X. Other (please specify)

[Answer]: A

## Question 4: Ports and React tooling

Which local ports and React build tool should be used?

A) Submission API on 8001, analytics API on 8002, React app built with Vite on 5173 (Vite fits Vitest)
B) Submission API on 8000, analytics API on 8001, React app with Vite on 3000
X. Other (please specify)

[Answer]: B
