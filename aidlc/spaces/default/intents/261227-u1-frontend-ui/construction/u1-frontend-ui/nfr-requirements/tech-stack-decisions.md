# Technology Decisions: u1-frontend-ui

**Inputs:** the team practices, `requirements.md` (NFR4, NFR5, NFR7 to NFR10), `functional-spec.md`, `contract-summary.md`, the refined mockups and the person's request.

## What runs in the browser

| Choice | Version | Why |
|--------|---------|-----|
| React and React DOM | 19.3.1 | Chosen by the person |
| React Router (`react-router`) | 8.5.5 | Approved by the person for the page addresses. Used as plain in-browser routes only |
| Plain CSS with variables | – | Approved design. No UI library |
| The browser's `fetch` and `AbortController` | – | They cover the time limit and cancelling, so no data-fetching library is needed |

These three packages are the only ones that reach the browser. Adding another needs the person's approval.

## Tools used only while developing

| Choice | Version | Why |
|--------|---------|-----|
| Vite and its React plugin | 8.4.6 and 6.4.0 | Chosen by the person; dev server on port 3000 |
| Vitest and its V8 coverage | 5.1.2 | Team practice |
| React Testing Library (`react`, `dom`, `user-event`, `jest-dom`) | 16.3.3, 10.4.2, 14.6.15, 8.0.0 | Team practice; tests find elements by role and label |
| jsdom | 29.1.1 | The page environment for tests. Versions 30 and 31 need Node 24.15 or newer; this one also runs on the installed Node 24.14 |
| ESLint and `@eslint/js` | 9.39.5 | Kept as a development-only tool. npm marks version 9 as no longer supported, so installing prints a warning. It is kept because the React plugin the team practice requires does not support version 10. We upgrade when the plugin does |
| ESLint plugins `react` and `react-hooks`, `globals`, `eslint-config-prettier` | 7.37.5, 7.1.1, 17.15.1, 10.2.0 | Team practice; the last one stops ESLint and Prettier disagreeing |
| Prettier | 3.10.3 | Team practice |

Versions are exact and locked by `package-lock.json`.

**Node.js 22.22 or newer within 22, or 24, or 26 and newer** is needed. `package.json` states it in `engines` as `^22.22.0 || ^24.0.0 || >=26.0.0`, and the README gives the same range. It was checked against the packages' own requirements:

| Package | Requires |
|---------|----------|
| React Router 8.5.5 | 22.22.0 or newer |
| Vitest 5.1.2 | 22.12 or newer within 22, or 24, or 26 and newer |
| Vite 8.4.6 and its React plugin | 20.19 or newer within 20, or 22.12 and newer |
| jsdom 29.1.1 | 20.19 or newer within 20, 22.13 or newer within 22, or 24 and newer |

## Quality requirements these choices serve

| ID | Requirement | How it is checked |
|----|-------------|-------------------|
| NFR4.1 | Every component has Vitest tests with the API calls mocked, about 5 to 8 each. They cover field messages, success, failure with input kept, and the loading, empty and error states | `npm test` |
| NFR4.2 | The field rule tests read the four files in `shared/examples/` and follow the README table there | `npm test` |
| NFR4.3 | Tests run on a fresh checkout with no `frontend/.env`, no running API and no MySQL | Run with no `.env` present |
| NFR4.4 | Coverage is reported, with no minimum | `npm run coverage` |
| NFR5.1 | The root README gives the steps to install, set up, start and test the UI, the end-to-end check, and the manual accessibility pass (keyboard only, screen reader, 200% and 400% zoom). It says to open `http://localhost:3000`, not `http://127.0.0.1:3000` | Following the steps |
| NFR7.1 | WCAG 2.1 AA for the items in `accessibility-checklist.md`: "Test" items by component tests, "Contrast" items by computing each colour pair's ratio, "Manual" items by the README steps | Tests, a contrast test, a manual pass |
| NFR7.2 | Designed and tested for 1024 px and wider. Below that the columns stack | Manual |
| NFR8.1 | `created_at` is shown in the browser's time zone as "24 Dec 2026, 14:05", with three-letter English months. The month names come from a fixed list, Jan to Dec, not from the browser's formatter, so the result is the same everywhere | Test all 12 months in a fixed time zone, including "5 Sep 2026, 14:05" |
| NFR9.1 | **Submission:** 201 is success and any 5xx is "could not submit", both without reading the body. A 422 in the agreed shape shows its messages word for word under their fields. A 422 that does not match the shape, and any other unexpected status, is "not confirmed" | Test each case, including a 5xx with an HTML body and a 201 with an empty body |
| NFR9.2 | **Analytics:** any wrong status or wrong answer shape is "could not load", never "not confirmed" | Test each case |
| NFR9.3 | The timeout result stays separate from the others, for the submission and for analytics | Tests |
| NFR10.1 | Prettier and ESLint pass with no errors before the pull request | `npm run format:check`, `npm run lint` |

## Choices turned down

| Option | Why not |
|--------|---------|
| TypeScript | The team practice is JavaScript |
| A UI, state or data-fetching library | Not approved, and the small amount of state stays inside two pages |
| React Router 7 or 6 | Both would work. Version 8 is the current one and supports the installed Node |
| Browser automation for the end-to-end check | US4.1 says it is manual |
