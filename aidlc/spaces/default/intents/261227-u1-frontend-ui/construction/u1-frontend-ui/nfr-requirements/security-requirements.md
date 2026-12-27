# Security Requirements: u1-frontend-ui

**Inputs:** `functional-spec.md`, `requirements.md` (NFR1, NFR2, NFR3, FR6.4), `contract-summary.md`, and the project rules.

## What needs protecting

- **Email addresses** of people who give feedback. They are typed in the form and must never appear on the analytics page.
- **MySQL connection details.** The UI never needs them and must never hold them.
- **The page itself.** Product names and comments are text anyone can type, so they are untrusted.

There is no login in version 1 (`requirements.md`), so the UI has no accounts, sessions or tokens.

## Requirements

| ID | Requirement | How it is checked |
|----|-------------|-------------------|
| NFR1.1 | `frontend/` holds no MySQL connection detail and has no database access; it only calls the two APIs over HTTP | Search of `frontend/` before the pull request |
| NFR1.2 | `frontend/.env` is ignored by git. `frontend/.env.example` is committed and holds only the two base URL settings | `git check-ignore frontend/.env` |
| NFR1.3 | The README and `.env.example` warn that every `VITE_` value ends up in the page, so no secret may be put there | Reading |
| NFR1.4 | The README's UI and end-to-end sections hold no MySQL host, port, user, password or real database name; the check's database is written `<e2e_database>`. The API and UI addresses may stay | Reading them before the pull request |
| NFR2.1 | The UI is served only from `http://localhost:3000`, the one origin the APIs allow. The Vite configuration sets `localhost` and port 3000 for both dev and preview, so no other device can open it. If the port is in use on the address Vite uses, it stops with an error. Known limit: a program holding it on another local address, such as `127.0.0.1`, does not stop the start | Test that reads the Vite configuration and the npm scripts, and fails if a setting or `--host` option exposes the server; manual start with the port taken on Vite's address |
| NFR2.2 | API calls send no credentials and set no header except `Content-Type` on the POST | Test |
| NFR2.3 | A missing or invalid base URL stops start and build with an error naming the setting. A valid one is `http` or `https`, a host and an optional port, with no path, query, fragment, user name or trailing slash | Tests of the check |
| NFR3.1 | Product names and comments are shown as plain text. `<script>` or `<b>` typed into either appears as typed | Test for the list and the table |
| NFR3.2 | API error messages are also shown as plain text | Test |
| NFR3.3 | `frontend/` never inserts HTML from data (`dangerouslySetInnerHTML`, `innerHTML`) | Search of `frontend/src` before the pull request |
| NFR3.4 | An unexpected `email` in an analytics answer is dropped in ApiClient and never reaches a page | Test |
| NFR3.5 | Typed values are never written to the console, to browser storage or to the page address | Tests of the form; search of `frontend/src` |

## Threats considered

| Threat | Answer |
|--------|--------|
| A comment carries a script | NFR3.1 to NFR3.3 |
| A person's email leaks to viewers | NFR3.4; the product and comment fields also refuse an email address (FR6.4). The APIs check again, because browser checks can be skipped |
| Another device on the network opens the UI | The dev server listens on this machine only (NFR2.1) |
| A harmful or vulnerable npm package | Few packages, exact versions in `package-lock.json`, and `npm audit` run and reported before the pull request |

## Not covered

- Login, roles and rate limits: out of scope for version 1.
- HTTPS and hosting headers: the app is never deployed. They must be added before any hosting.
