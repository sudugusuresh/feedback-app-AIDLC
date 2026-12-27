# Infrastructure Specification: u1-frontend-ui

The UI runs on the developer's machine only. Nothing is deployed.

**Inputs:** `performance-design.md`, `security-design.md`, `logical-components.md`, `components.md`, `functional-spec.md`, `contract-summary.md`, and the team practices.

## Deployment

| Facet | Choice | Rationale |
|-------|--------|-----------|
| Compute | One Vite dev server started with `npm run dev` | Team practice: plain tools, no Docker |
| Address | `http://localhost:3000`, strict port, this machine only | The only origin the APIs allow (NFR2.1) |
| Outgoing calls | From the browser to `http://127.0.0.1:8000` and `http://127.0.0.1:8001` | The two API contracts |
| Build | `npm run build` writes `frontend/dist/`; `npm run preview` serves it at the same address | Shows that a build works. It is not deployed |
| Storage | None | The UI saves nothing (NFR3.5) |
| Line endings | `frontend/.gitattributes`: `* text=auto eol=lf` | Prettier expects LF, and git on Windows may check out CRLF |
| Environments | One: local. Tests need no server and no `.env` | Team practice, NFR4.3 |
| Infrastructure as code | None | There is nothing to provision |
| Size | Any machine that runs Node.js in the supported range | One person, two small pages |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---------|------|---------------|-------|
| Submission API | receives feedback | `VITE_SUBMISSION_API_URL` | Built by U2; must be running to submit |
| Analytics API | gives ratings and the feedback list | `VITE_ANALYTICS_API_URL` | Built by U3; must be running to view |
| npm registry | supplies packages at install time | `package-lock.json` | Not needed to run |

The UI has no database service. MySQL is reached only by the two APIs.

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|-----------------|------------|----------------|-----------------|
| `shared/examples/` | U2 | U1 | Read only, in tests |
| Root `README.md` | U2 (skeleton) | U1 | U1 changes only the UI and end-to-end parts |
| `<e2e_database>` | the person | U2 and U3, during the end-to-end check | The UI never connects to it |
