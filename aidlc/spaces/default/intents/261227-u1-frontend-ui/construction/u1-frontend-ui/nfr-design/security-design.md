# Security Design: u1-frontend-ui

How the UI meets NFR1.1 to NFR3.5.

**Inputs:** `security-requirements.md`, `tech-stack-decisions.md`, `functional-spec.md`, `contract-summary.md`.

## Text from people and from the APIs (NFR3.1 to NFR3.3)

- Product names, comments and API messages are only ever given to React as text. React then shows `<script>` or `<b>` as the characters typed.
- ESLint's `react/no-danger` rule is set to error, so inserting HTML from data fails the lint check. A search for `innerHTML` before the pull request covers the direct browser call, which that rule does not see.
- Line breaks in comments are kept with CSS (`white-space`), not by building HTML.

## Personal data (NFR3.4, NFR3.5)

- ApiClient builds each analytics result from a fixed list of fields. An `email` in the answer is never copied, so no page can show it by mistake.
- The form's values live only in the form's own state. They are sent in the POST body and nowhere else.
- The form always stops the browser's own submit first, so values never reach the page address.
- ESLint's `no-console` rule is set to error, and `localStorage` and `sessionStorage` are listed as not allowed, also when written through `window`, `globalThis` or `self` (`no-restricted-globals` and `no-restricted-properties`).
- Before the pull request, `frontend/src` is searched for HTML insertion, console output and browser storage. The exact commands are in `cicd-pipeline.md`.

## Only ApiClient calls the APIs (NFR1.1, NFR2.2)

- ESLint refuses `fetch` and `XMLHttpRequest` in every source file except ApiClient's, also when written through `window`, `globalThis` or `self`.
- ApiClient sends `Content-Type: application/json` on the POST, no other header, and asks the browser to leave out credentials.

## Settings (NFR1.2 to NFR1.4, NFR2.3)

| Item | Design |
|------|--------|
| Settings | `VITE_SUBMISSION_API_URL` and `VITE_ANALYTICS_API_URL`, read from `frontend/.env` |
| `.env.example` | The two names with the two local addresses, and the warning that every `VITE_` value ends up in the page, so no secret may be put there |
| Git | `.env` is already ignored by the root `.gitignore`. A new `frontend/.gitignore` covers installed packages, the build, the coverage report and every `.env.*` file, which Vite would also read. `.env.example` is kept |
| Check | One small function checks both settings. The Vite configuration calls it on dev, build and preview, and stops with an error naming the setting |
| Rule | `http` or `https`, a host, an optional port, and nothing after it. The function compares the text as written, because a parsed address would hide a trailing slash |
| Tests | Vitest has its own configuration with its own test values, so no `.env` is needed and the check never blocks `npm test` |
| README | UI and end-to-end sections use `<e2e_database>` and hold no MySQL details. The UI section carries the same `VITE_` warning as `.env.example` |

## Served to this machine only (NFR2.1)

- The Vite configuration sets host `localhost`, port 3000 and strict port for dev and for preview.
- No npm script passes `--host` or `--port`.
- A test reads the configuration and the scripts and fails if any of this changes.
- **Known limit, accepted by the person:** `localhost` can mean two local addresses. On this machine Vite uses `::1`, and strict port stops the start only when port 3000 is held there. When another program holds it on `127.0.0.1`, `0.0.0.0` or `::`, the UI still starts (tried with Vite 8.4.6). No extra port check is added.

## Browser checks are not protection

The field rules help the person typing. Anyone can skip them, so the submission API checks everything again. The UI never assumes its own check was enough: it handles a 422 after a check that passed.

## Packages

Exact versions in `package.json`, locked in `package-lock.json`, installed with `npm ci`. `npm audit` is run before the pull request and its result is reported.
