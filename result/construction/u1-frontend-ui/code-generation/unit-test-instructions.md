# Unit Test Instructions: u1-frontend-ui

## Framework and setup

- **Tools:** Vitest with jsdom, React Testing Library (`react`, `dom`, `user-event`, `jest-dom`) and V8 coverage. Versions are exact in `frontend/package.json`.
- **Configuration:** `frontend/vitest.config.js`, separate from `vite.config.js`. It sets the two base URLs to test values and the time zone to `Asia/Kolkata`.
- **Prerequisites:** Node.js 22.22 or newer within 22, or 24, or 26 and newer, and `npm ci` run once in `frontend/`. No `frontend/.env`, running API or MySQL is needed.

## Commands (this unit only)

Run from the workspace root. `--prefix frontend` limits every command to this unit.

Runner check (it works before any test exists, Step 2):

```bash
npm --prefix frontend test -- --passWithNoTests
```

All of this unit's tests:

```bash
npm --prefix frontend test
```

The same tests, with coverage reported:

```bash
npm --prefix frontend run coverage
```

Format and lint checks:

```bash
npm --prefix frontend run format:check
npm --prefix frontend run lint
```

## Expected coverage targets

There is no floor (team Testing Posture). Coverage is measured and reported, and no threshold is set in any configuration.

## Tests per component (Standard strategy)

| Test file | Component | Kind | About |
|-----------|-----------|------|-------|
| `checkBaseUrls.test.js`, `viteConfig.test.js`, `lintRules.test.js` | settings, dev server, lint rules | unit | 18 |
| `sharedExamples.test.js`, `feedbackRules.test.js` | FeedbackRules | unit | 10, plus one per shared example and field |
| `formatDate.test.js`, `cutComment.test.js` | display helpers | unit | 10, the months parametrized |
| `apiClient.test.js` | ApiClient | unit | 25 |
| `fields.test.jsx`, `StatusBanner.test.jsx` | form parts | component | 11 |
| `FeedbackForm.test.jsx` | FeedbackForm | component | 15 |
| `analyticsSections.test.jsx`, `AnalyticsDashboard.test.jsx` | analytics page | component | 18 |
| `App.test.jsx` | AppShell | integration | 7 |
| `contrast.test.js` | colour variables | unit | one per colour pair |

## Mocking and stubbing

- **`apiClient.test.js`** replaces `fetch` and uses a controlled clock for the 10-second limit. One case has a body that never finishes.
- **Page tests** replace `fetch`, not ApiClient, so the page and ApiClient are tested together. No test makes a real network call: an unexpected call fails the test.
- **Late answers** are held back and released by the test in a chosen order, to prove that only the latest filter choice is shown.
- **Not mocked:** the field rules, the router and the date helper.

## Test data

- The rule tests read `shared/examples/*.json` directly and never change or copy them.
- API answers are written by hand from `contract-summary.md`.
- Emails use `example.com`, except the three rule cases with `company` addresses. No test holds a secret, a MySQL detail or a real database name.
