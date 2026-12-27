# Code Generation Plan: u1-frontend-ui

## Summary

- Builds: the React UI at `http://localhost:3000` with the feedback form and the analytics page, plus the UI and end-to-end sections of the root README
- Touches: `frontend/` (new) and the UI and end-to-end parts of `README.md`; `shared/`, `submission-api/` and `analytics-api/` are not changed
- Tests: about 110 Vitest tests with the API calls mocked (field rules, API calls, settings, form, analytics page, routes, contrast), then a manual end-to-end check with both real APIs

## Inputs

- `functional-design/` (`functional-spec.md`, `frontend-components.md`)
- `nfr-requirements/`, `nfr-design/` and `infrastructure-design/`, including the fixes agreed at each approval
- `inception/contract-design/contract-summary.md` (C1, C2, C5)
- `inception/refined-mockups/` (`mockups.md`, `interaction-spec.md`, `design-system-mapping.md`, `accessibility-checklist.md`)
- `inception/units-generation/unit-of-work.md` (U1), `inception/user-stories/stories.md`, `inception/requirements-analysis/requirements.md`
- `shared/examples/README.md`

**The person's standing instructions:**

- Work only in `frontend/` and the UI and end-to-end parts of the root README.
- Propose any contract change to the lead; never make it.
- Add no UI, state or data-fetching library without approval. The packages are exactly those in `tech-stack-decisions.md`.
- Write no real database name, MySQL detail or password in any file. The check's database is `<e2e_database>`.

## Layout

```
frontend/
  package.json, package-lock.json, .env.example, .gitignore, .gitattributes
  .prettierrc.json, .prettierignore, eslint.config.js, vite.config.js, vitest.config.js, index.html
  config/checkBaseUrls.js
  src/
    main.jsx, App.jsx
    api/apiClient.js
    rules/feedbackRules.js
    format/formatDate.js, format/cutComment.js
    components/   AppHeader, StatusBanner, FieldMessage, TextField, TextArea,
                  RatingInput, SubmitButton, SectionState, OverallRatingCard,
                  ProductRatingsTable, FeedbackList, FilterToggle, FeedbackCard
    pages/        FeedbackForm, AnalyticsDashboard, NotFoundPage
    styles/       tokens.css, base.css, and one file per component that needs one
  tests/          the test files named below
```

Tests are kept in `frontend/tests/`, apart from the application code, so the two can be searched separately before the pull request.

## Steps

- [x] **Step 1: Branch, project skeleton and configuration.**
  - Create the branch `u1-frontend-ui` from `main` (team practice). Nothing is committed.
  - `package.json`: exact versions from `tech-stack-decisions.md`; `engines.node` is `^22.22.0 || ^24.0.0 || >=26.0.0`; scripts `dev`, `build`, `preview`, `test` (`vitest run`), `coverage`, `lint` (no warnings allowed), `format`, `format:check`. No script passes `--host` or `--port`. Run `npm install` once to create `package-lock.json`.
  - `.gitignore`: `node_modules`, `dist`, `coverage`, `.env.*`, with `.env.example` kept. `.gitattributes`: `* text=auto eol=lf`.
  - `.env.example`: the two settings with the two local addresses, and the warning that every `VITE_` value ends up in the page, so no secret may be put there. Create the local, ignored `frontend/.env` from it.
  - `config/checkBaseUrls.js`: checks both settings and throws an error naming the wrong one. Valid is `http` or `https`, a host, an optional port and nothing after it.
  - `vite.config.js`: host `localhost`, port 3000 and strict port for dev and preview; calls the check for dev, build and preview.
  - `eslint.config.js`: React and React Hooks plugins; `react/no-danger`, `no-console`; `fetch` and `XMLHttpRequest` refused outside `apiClient.js`; `localStorage` and `sessionStorage` refused everywhere; all of these also through `window`, `globalThis` and `self`.
  - `index.html` with `lang="en"`; a minimal `main.jsx`.
  - *Stories: US3.1, US3.5, US4.1.*
- [x] **Step 2: Test runner.**
  - `vitest.config.js`, separate from `vite.config.js`: jsdom, the setup file, its own test values for the two settings, the `Asia/Kolkata` time zone, and V8 coverage of `src/` and `config/` with no minimum.
  - `tests/setup.js`: the jest-dom matchers, cleanup after each test.
  - Run the runner check from `unit-test-instructions.md` to prove that it works.
  - *Stories: all.*
- [x] **Step 3: Settings and lint rules: tests.**
  - `tests/checkBaseUrls.test.js`: valid values with and without a port, a missing and an empty value, a trailing slash, a path, a query, a fragment, a user name, another scheme; the error names the setting.
  - `tests/viteConfig.test.js`: host, port and strict port for dev and preview; no script exposes the server; the configuration calls the check.
  - `tests/lintRules.test.js`: ESLint refuses each forbidden form, including `window.fetch` and `globalThis.localStorage`, and allows `fetch` in `apiClient.js`.
  - *Stories: US3.1, US3.5.*
- [x] **Step 4: Business logic: implement.**
  - `rules/feedbackRules.js`: the trim set (Unicode White_Space plus U+FEFF), code point counts, the email shape, and each field's rules in order with the exact messages.
  - `format/formatDate.js`: "5 Sep 2026, 14:05" in local time from a fixed month list.
  - `format/cutComment.js`: the 200 code point cut.
  - *Stories: US3.2, US3.4, US3.6.*
- [x] **Step 5: Business logic: tests.**
  - `tests/sharedExamples.test.js`: reads the four files in `shared/examples/` by name and applies the README table, including which fields an example without `field` applies to.
  - `tests/feedbackRules.test.js`: rule order, code points against limits, the rating, U+0085 trimming, U+017F and U+212A are not letters; rejects `name@company.co-uk` and `a@b.c0mm`, accepts `name@company.co.uk`.
  - `tests/formatDate.test.js`: all 12 months, "5 Sep 2026, 14:05", and a time whose local date differs from its UTC date.
  - `tests/cutComment.test.js`: 200 and 201 code points, no space, emoji, line breaks.
  - *Stories: US3.2, US3.4, US3.6.*
- [x] **Step 6: API calls: implement** (`api/apiClient.js`).
  - One shared call function with the 10-second limit over the whole answer. The timer gives `timeout`, the page gives `cancelled`, and whichever happens first decides.
  - Submission results in the order of `functional-spec.md`, reading the body only for a 422. Analytics results, reading the body only for a 200, checking its shape and copying only the listed fields.
  - `Content-Type` only on the POST, no credentials, no retry.
  - *Stories: US3.1, US3.3, US3.4, US3.5, US3.6, US3.7.*
- [x] **Step 7: API calls: tests** (`tests/apiClient.test.js`, `fetch` mocked).
  - Submission: 201 with an empty body; 500 and 503 with an HTML body; no answer; a 422 in the agreed shape; a 422 that is not JSON, has no errors, or names an unknown field; 400, 404, 405 and an unexpected 200.
  - Timeout before the answer and while the body is being read; one request only after every failure.
  - Analytics, for each call: data, empty data, wrong status, wrong shape, no answer, timeout. Cancelled is separate from timeout and from could not load, before the answer and while the body is being read. An `email` in the answer is dropped. The average stays the same text.
  - Address, method, body and headers of each call.
  - *Stories: US3.1, US3.3 to US3.7.*
- [x] **Step 8: Screens: implement.**
  - Styles from `design-system-mapping.md`, with every focus ring, 44 px targets, and two columns from 1024 px.
  - `App.jsx`: routes, `/` to `/feedback` replacing the history entry, tab titles, skip link, focus to `<main>` when the focused element is gone.
  - `FeedbackForm` and its parts: the state machine, focus rules, banners and busy state of `functional-spec.md` and `interaction-spec.md`; a flag outside the screen state so that a fast double submit sends one request.
  - `AnalyticsDashboard` and its parts: three requests together, latest filter wins, each section on its own, "Try again" per section, "Show more", list announcement.
  - Product names, comments and API messages as plain text. `data-testid` on every control a person can use.
  - *Stories: US3.1 to US3.7.*
- [x] **Step 9: Screens: tests** (React Testing Library, finding elements by role and label, API calls mocked).
  - `tests/fields.test.jsx`: labels, messages linked to fields, counts, rating by keyboard, read-only and busy.
  - `tests/StatusBanner.test.jsx`: roles, texts, "Try again".
  - `tests/FeedbackForm.test.jsx`: success and clearing; each failure text with values kept; field errors word for word; nothing sent when a check fails; double submit; Enter; banner and message clearing; the focus table; "Try again"; typed values never in the console, storage or address.
  - `tests/analyticsSections.test.jsx`: the card, table and list when loaded, empty, loading and failed; `<script>` shown as typed; averages shown exactly as sent; "Show more".
  - `tests/AnalyticsDashboard.test.jsx`: three requests at once; one failing section; filter change reloads only the list; quick filter changes, with late answers both good and bad; "Try again" and then a filter change; leaving the page cancels.
  - `tests/App.test.jsx`: routes, titles, current link, skip link, not-found page, focus.
  - `tests/contrast.test.js`: each colour pair in `design-system-mapping.md` against its target, read from `tokens.css`. A value that fails is darkened and the change is noted in the code summary.
  - *Stories: US3.1 to US3.7.*
- [x] **Step 10: Checks before the pull request.** Run checks 1 to 12 and 14 of `cicd-pipeline.md`, except those that need a commit or the APIs' `.env` files. Record each result in the code summary, and anything not run with its reason. Also start the UI with port 3000 held on `::1`, which must fail, and on `127.0.0.1`, which is only recorded.
  - *Stories: US3.1 to US3.7.*
- [x] **Step 11: Root README, UI and end-to-end parts only.**
  - The `frontend/` row of the status table.
  - A UI section: Node.js range, install, settings with the `VITE_` warning, start, "open `http://localhost:3000`, not `http://127.0.0.1:3000`", tests, checks before the pull request, and the manual accessibility pass with its expected results.
  - An end-to-end section: the ten steps of `functional-spec.md`, Workflow 5, with `<e2e_database>`.
  - *Stories: US4.1.*
- [ ] **Step 12: End-to-end check with both real APIs.** Done in the main conversation with the person after the build, because it needs their MySQL details. They type any password into the two API `.env` files themselves. It follows the README steps, and both `MYSQL_DATABASE` values are restored afterwards.
  - *Stories: US4.1 (AC4.1.1 to AC4.1.3).*

## Not part of this plan

- Committing, pushing and opening the pull request: done only when the person asks. The fresh-clone format check follows the first commit.
- The status row of `analytics-api/` in the root README still says "not built yet". It is outside this unit's part of the README, so it is left for the lead.

## Story-to-step traceability

| Story | Steps |
|-------|-------|
| US3.1 Submit feedback | 1, 3, 6, 7, 8, 9 |
| US3.2 Checks before sending | 4, 5, 8, 9 |
| US3.3 Failures keep the typed data | 6, 7, 8, 9 |
| US3.4 to US3.7 Analytics page and moving between pages | 4, 5, 6, 7, 8, 9 |
| US4.1 End to end | 1, 11, 12 |

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "team",
  "ordering": "Implement each applicable testable layer of a unit first, then write and run that layer's tests before the unit is considered done.",
  "scope": "classic",
  "test_strategy": "standard",
  "project_type": "greenfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "We write automated tests for every unit, after implementing each testable layer.\n\n- **Methodology**: test-after\n- **Ordering**: Implement each applicable testable layer of a unit first, then write and run that layer's tests before the unit is considered done.\n- **Methodology evidence**: The person chose test-after in the interview (Q4, answer A), which is also the `org.md` default for the `classic` scope; the request asks for automated tests for each unit without naming a test-first method.\n- Test strategy is `Standard`; it sets test volume and types.\n- No coverage floor: coverage is measured and reported (pytest-cov for the\n  APIs, Vitest coverage for the UI) but never fails a build (Q5).\n- APIs (Units 2 and 3): `pytest` with FastAPI's `TestClient`, covering valid\n  submissions, missing, blank and invalid fields, and empty-data analytics\n  responses.\n- API tests run against a separate MySQL test database, configured through its\n  own `.env` values and never the development database (Q6).\n- UI (Unit 1): Vitest with React Testing Library; component tests mock the\n  backend API calls (Q7).\n- Every unit's existing tests stay green before its pull request merges."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Keep the existing test suite green.",
      "This scope adds no extra new-test floor beyond the selected test strategy."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "test-after",
    "runner_step": "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
      "Data model / database behavior - implement.",
      "Data model / database behavior - write and run its tests after implementation.",
      "Repository / data access - implement.",
      "Repository / data access - write and run its tests after implementation.",
      "Business logic - implement.",
      "Business logic - write and run its tests after implementation.",
      "API / endpoint - implement.",
      "API / endpoint - write and run its tests after implementation.",
      "Frontend behavior - implement.",
      "Frontend behavior - write and run its tests after implementation.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:0edf17b55e9b42379efbe3a0c4d84ad5f7ab5c1e478a61809dddd0a0c8ec30f6",
  "contract_sha256": "sha256:3a1c33c11468db7c10a24f05383463b00944fdf99204cc000e7124feb4a084b9"
}
```
