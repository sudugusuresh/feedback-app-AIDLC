# Logical Components: u1-frontend-ui

Which part of the UI carries which quality rule, and how far a failure can spread.

**Inputs:** `functional-spec.md`, `frontend-components.md`, `performance-requirements.md`, `security-requirements.md`, `tech-stack-decisions.md`, `contract-summary.md`.

## Parts and what they carry

| Part | Carries |
|------|---------|
| Settings check | Valid base URLs, or a clear stop (NFR2.3) |
| ApiClient | Time limit, result rules, field list, no credentials, no retry (NFR2.2, NFR3.4, NFR6.1, NFR6.5, NFR9.1 to NFR9.3) |
| FeedbackRules | The field rules, tested against `shared/examples/` (NFR4.2) |
| FeedbackForm | One request per submit, messages word for word, focus, values kept (NFR3.5, NFR6.4, NFR6.6, NFR7.1) |
| AnalyticsDashboard | Three requests together, latest filter wins, each section on its own (NFR6.2, NFR6.3, NFR6.6) |
| Display helpers | Date text and comment cut, with no state (NFR8.1) |
| Stylesheet variables | Colours that meet the contrast targets, and the 1024 px rule (NFR7.1, NFR7.2) |
| Vite, Vitest, ESLint and Prettier configuration | Localhost only, tests without `.env`, the lint rules (NFR2.1, NFR4.3, NFR10.1) |

## How far a failure spreads

| Failure | What stops working | What keeps working |
|---------|--------------------|--------------------|
| Submission API down | Sending; the form shows its banner and keeps the text | The analytics page |
| Analytics API down | All three sections show their own message | The feedback page |
| One analytics call fails | That section only | The other two sections |
| MySQL down | Both APIs answer 5xx, so the UI shows the same messages as above | Moving between pages, typing in the form |
| Setting missing or invalid | The UI does not start or build | – |

An unexpected programming error while drawing a page makes the whole app go blank, including the header and its links, until the page is reloaded. No error screen is added, because no requirement asks for one.

## Accessibility in the design (NFR7.1)

- **Test items** are checked by finding elements by role and label, so a missing label fails a test.
- **Contrast items** are checked by a test that reads the colour variables from the stylesheet and computes each pair's ratio against its target in `design-system-mapping.md`.
- **Manual items** are the README steps: keyboard only, screen reader, 200% and 400% zoom.

## Dates (NFR8.1)

The helper reads day, month, year, hour and minute in the browser's time zone and takes the month from a fixed list, Jan to Dec. The tests run in the `Asia/Kolkata` time zone (UTC+5:30), set in the Vitest configuration so it works in every shell. They cover all 12 months and one time whose local date differs from its UTC date, so a helper that wrongly showed UTC would fail.

## Shared with other units

Only the two HTTP contracts and, in tests, the read-only files in `shared/examples/`. No code, process or storage is shared.
