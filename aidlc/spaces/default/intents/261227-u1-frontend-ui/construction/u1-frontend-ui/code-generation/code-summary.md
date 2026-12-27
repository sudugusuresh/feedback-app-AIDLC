# Code Summary: u1-frontend-ui

All 12 plan steps are done on the local branch `u1-frontend-ui`, cut from `main` at 0e93d10. Nothing is committed. The end-to-end check with both real APIs ran on 2026-12-27; see "End-to-end check" below.

## Files created or modified

| Path | What it holds |
|------|---------------|
| `README.md` (changed) | `frontend/` status row, "U1: React UI" section, "End-to-end check" section |
| `frontend/` root | package files, Vite, Vitest, ESLint and Prettier configuration, `.env.example`, `.gitignore`, `.gitattributes`, `index.html` |
| `frontend/config/checkBaseUrls.js` | the check of the two base URL settings |
| `frontend/src/api/apiClient.js` | the only code that calls the APIs |
| `frontend/src/rules/`, `frontend/src/format/` | field rules, date text, comment cut |
| `frontend/src/pages/`, `frontend/src/components/`, `frontend/src/App.jsx`, `frontend/src/main.jsx` | the pages, their parts, routes and focus |
| `frontend/src/styles/` | colour and size variables, page styles, one file per part |
| `frontend/tests/` | 15 test files, the shared set-up and the page tests' stand-in for `fetch` |

`shared/`, `submission-api/` and `analytics-api/` are unchanged. Left on disk and ignored by git: `frontend/.env`, `node_modules/`, `dist/`, `coverage/`.

## Key decisions

- The timer and the page's cancel each end the wait themselves, so a body that never finishes cannot hold a page.
- The double-submit guard is set before the screen redraws. Removing it on purpose made two tests fail.
- The API addresses are `http://127.0.0.1:8000` and `:8001` (decision FD1); the contract's examples write `localhost`.
- An analytics time must carry `Z` or an offset, and the list answer must carry `filter`. Otherwise the section shows "Could not load".
- A 422 entry with a blank message counts as "not confirmed".
- All 18 colour pairs meet their targets with the design's values; none was darkened.

## Tests

306 tests in 15 files pass; lint and format checks pass. The main conversation reran all three after the build.

| Coverage | Result |
|----------|--------|
| Statements | 99.18% |
| Branches | 99.53% |
| Functions | 100% |
| Lines | 99.37% |

Not covered: `main.jsx`, and one second-barrier branch in `FeedbackForm.jsx`. The total is above the planned "about 110" because each shared example and table case counts as one test.

## Checks from `cicd-pipeline.md`

| Check | Result |
|-------|--------|
| 1 install, 3 lint, 4 tests with coverage, 5 tests without `.env`, 7 build | pass |
| 2 format | pass here; the fresh-clone part needs a commit |
| 6 build with a bad address | pass: both builds stop and name the right setting |
| 8 and 9 package audits | pass: 0 known problems |
| 10 and 11 `.env` files and ignore rules | pass |
| 12 searches A, B, C | pass; B finds 5 lines, all of them tests that prove a rule |
| 12 search D, real password and database names | pass: nothing in `frontend/` or `README.md`, for the end-to-end database and the restored values |
| 13 README reading | the developer's search of the new sections found no MySQL detail |
| 14 other folders unchanged | pass |
| Hand check 3, port 3000 held on `::1` | pass: the start stops with an error |
| Port 3000 held on `127.0.0.1` | the UI starts: the recorded known limit |

## End-to-end check

It ran with the real UI, both real APIs and the separate, empty `<e2e_database>`. Both `MYSQL_DATABASE` values were restored afterwards.

| Criterion | Evidence |
|-----------|----------|
| AC4.1.1 submit | four submissions from the browser were answered 201, and the first three rows were read back from the table |
| AC4.1.2 dashboard | the browser loaded all three sections and all three filters, each answered 200. With three feedbacks the API returned an average of 4.3, the newest first and no email |
| AC4.1.3 CORS | the browser's preflight requests were answered 200 and the submissions after them succeeded |

- The person tested by hand and reported "all operations working fine". They did not report the banner, the dashboard figures or the console one by one.
- They used their own products and comments instead of "Phone X" and "End-to-end check".

## Not executed

| Check | Reason |
|-------|--------|
| Keyboard-only, screen reader and zoom passes | done by hand by a person |
| Fresh-clone format check | needs the first commit |
| `npm run preview` | not started; its settings are tested in `viteConfig.test.js` |

The developer also tried the UI in headless Edge against two stand-in APIs, and fixed two small defects in the rating field. This does not replace the checks above.

## Deviations from the plan

- "Submitting…" is announced from a status line after the form, not inside the button, because some screen readers stay silent inside a busy element.
- `react/prop-types` is off: it needs a package that is not approved.
- Helper files that the plan does not name: `Icons.jsx`, `LabelledField.jsx`, `useSectionReload.js`, `useSection.js`, `tests/stubApi.js`.
- Two size variables were added: `--border-width-error` and `--focus-offset`. Below 640 pixels some padding is smaller, for 400% zoom.
- `vitest.config.js` upper-cases the drive letter, because all tests fail when a Windows terminal is in `d:\`. It changes an internal Vitest property, so recheck it when Vitest is updated.
- The test time limit is 30 seconds, because loading ESLint in the lint tests can pass the default 5 seconds.

## Known points

- **Open defect:** the UI's dev server reloads the page when a file in `frontend/coverage/` changes, which can clear a half-filled form. Seen at least 8 times during the end-to-end check. The fix is to ignore that folder in `vite.config.js`.
- The browser asks for `favicon.ico` and gets a 404. The design has no icon.
- npm warns that ESLint 9 is no longer supported. Moving to 10 waits for the React plugin, as agreed.
- The `analytics-api/` row of the root README still says "not built yet". It is left for the lead.
