# Discovered Rules

> Hard constraints the person stated in their request (recorded in
> `aidlc-state.md` `**Project**` and `project-description.json`). Only stated
> constraints appear here; practices chosen in the interview live in
> `team-practices.md`.

## Mandated

- ALWAYS read the MySQL connection details from a `.env` file that is excluded from version control.
- ALWAYS ask the person for the MySQL connection details when they are first needed, rather than inventing or assuming values.
- ALWAYS configure CORS on the FastAPI services so the React frontend can call the APIs.
- ALWAYS ship automated tests for each of the three units.
- ALWAYS document the steps to run every unit, and its tests, locally.

## Forbidden

- NEVER hardcode MySQL connection details (host, port, user, password, database name) in source code, committed configuration, tests, or documentation.
- NEVER commit a `.env` file to the repository.
- NEVER let the React frontend access the database directly; it uses only the backend APIs.
