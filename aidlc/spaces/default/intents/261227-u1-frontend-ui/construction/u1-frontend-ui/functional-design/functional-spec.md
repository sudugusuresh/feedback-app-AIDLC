# Functional Specification: u1-frontend-ui

This file says how the Frontend UI behaves: its workflows, its screen states and the decisions made on each answer from the two APIs. Component structure, props and field rules are in `frontend-components.md`.

**Inputs:** `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md`, `requirements.md`, `components.md`, `contract-summary.md`, `shared/examples/README.md`, and the approved `mockups.md`, `interaction-spec.md`, `design-system-mapping.md` and `accessibility-checklist.md`.

**Stories implemented** (`stories.md`): US3.1, US3.2, US3.3, US3.4, US3.5, US3.6, US3.7, and the UI and end-to-end part of US4.1.

**Precedence:** the interaction specification holds the exact texts, focus rules and layout, and the contract summary holds the API shapes. This file does not change them. Where they leave a detail open, "Decisions made here" settles it.

## Workflow 1: Give feedback

1. The person opens `/feedback`, or `/`, which goes to `/feedback` and replaces the history entry. The form is empty and shows no messages.
2. The person types. The comment count is always shown, and the product count from 80 characters. Counts are code points after trimming.
3. The person submits, with the button, with Enter in a one-line field, or with "Try again".
4. If a request is already running, the attempt is ignored. This check is immediate and does not wait for the screen to redraw, so two very fast clicks send one request.
5. Any banner is removed. All four fields are checked, each showing the message of the first rule it fails.
6. If any field fails, nothing is sent and focus goes to the first field with a message, in form order: product, email, rating, comment.
7. If all pass, one request is sent with the trimmed text values and the rating as a whole number. The form is busy until the result arrives, for at most 10 seconds.
8. The result decides what is shown:

| Result | Shown | Typed data | Focus |
|--------|-------|------------|-------|
| success | Banner "Feedback submitted" | cleared; the form checks only on Submit again | success banner |
| field errors | each API message, word for word, under its field; no banner | kept | first rejected field, in form order |
| could not submit | Banner "Your feedback could not be submitted. Please try again." with "Try again" | kept | error banner |
| timeout | Banner "The server took too long to answer. Please try again." with "Try again" | kept | error banner |
| not confirmed | Banner "Something went wrong. Your feedback was not confirmed. Please try again." with "Try again" | kept | error banner |

9. After the first attempt, each field is checked again whenever it changes, until a success. An API message on a field is removed when that field is edited; messages on other fields stay.
10. Editing any field or choosing a rating removes the banner, whichever kind it is.
11. "Try again" repeats steps 4 to 8 with the current values. When the check passes, focus moves to the Submit button.

Nothing is ever sent again without the person asking (no automatic retry).

### Form states

```mermaid
stateDiagram-v2
    [*] --> Pristine
    Pristine --> Checked: submit, a field fails
    Pristine --> Sending: submit, all pass
    Checked --> Checked: edit, or submit with a failing field
    Checked --> Sending: submit, all pass
    Sending --> Pristine: success (cleared, success banner)
    Sending --> Checked: field errors (messages under fields)
    Sending --> Checked: could not submit, timeout or not confirmed (error banner)
```

<!-- Text fallback: Pristine goes to Checked when a submit finds a failing field, or to Sending when all pass. Checked stays Checked on edits and failed submits, and goes to Sending when all pass. Sending goes to Pristine on success, or to Checked on any of the four failures. -->

- **Pristine:** fields are checked only on submit.
- **Checked:** a field is also checked each time it changes.
- **Sending:** text fields are read-only, rating changes are ignored, submit attempts are ignored, the form is marked busy and "Submitting…" is announced.

## Workflow 2: Turn an answer into one result

ApiClient is the only part that contacts the APIs. One 10-second limit covers the whole call, including reading the answer's body.

**Submission** (contract C1 and C5), first match wins:

1. The limit passes: **timeout**.
2. No answer (network or CORS failure): **could not submit**.
3. Status 201: **success**, without reading the body.
4. Status 500 to 599: **could not submit**, without reading the body.
5. Status 422, with a body whose `errors` has at least one entry, and every entry names `product`, `email`, `comment` or `rating` and has a text message: **field errors**. If a field appears twice, its first message is used.
6. Anything else: **not confirmed**.

**Analytics** (contract C2), for each section separately:

1. The limit passes: **timeout**.
2. No answer, any status other than 200, or a body not in the expected shape: **could not load**.
3. Otherwise: **data**, holding only the fields the page uses. Any other field, such as an unexpected `email`, is dropped here and never reaches a page.

An analytics call the page itself cancels ends as **cancelled**, which pages ignore. It is never reported as timeout or could not load. Only the 10-second timer produces timeout.

A body is in the expected shape when every required field has the right type. Two more cases count as the wrong shape, because they could only be shown as nonsense: a count above 0 with no average, and a `created_at` that is not a date.

## Workflow 3: Read the insights

1. The person opens `/analytics`. Three requests start together: the overall rating, the product ratings and the feedback list with Recent chosen.
2. Each section moves on its own through the states below. One failing section never affects the others.
3. The person picks a filter. Only the list reloads.
4. The person presses "Show more" on a long comment. Only that card expands.
5. "Try again" in a failed section repeats only that section's request; the list repeats the filter now chosen.

### Section states

```mermaid
stateDiagram-v2
    [*] --> Loading
    Loading --> Loaded: data with entries
    Loading --> Empty: data with no entries
    Loading --> Failed: could not load, or timeout
    Failed --> Loading: Try again
    Loaded --> Loading: filter changed (list only)
    Empty --> Loading: filter changed (list only)
    Failed --> Loading: filter changed (list only)
    Loading --> Loading: filter changed (list only)
```

<!-- Text fallback: each section starts Loading and becomes Loaded, Empty or Failed. Try again moves Failed to Loading. In the feedback list only, choosing a filter moves any state to Loading. -->

| Section | Loaded | Empty | Failed |
|---------|--------|-------|--------|
| Overall rating | "3.8 / 5", "from 37 feedbacks" ("from 1 feedback" for one) | "– / 5", "No feedback yet" | Could not load the overall rating. |
| Product ratings | one row per product, in the API's order | headings and one row "No feedback yet." | Could not load the product ratings. |
| Feedback list | up to 10 cards, in the API's order | "No feedback yet." and a link to the form | Could not load the feedback list. |

Both failures, could not load and timeout, show the section's one message with "Try again".

### Latest filter wins

Each list request belongs to the filter choice that started it. Choosing another filter cancels the earlier request, and an answer is used only if its request is still the latest one. A late answer, success or failure, changes nothing on the page. This also holds for a request started by "Try again".

## Workflow 4: Move between pages

- The header links open `/feedback` and `/analytics`. Any other address shows "Page not found" with links to both.
- Each address sets its own tab title.
- Leaving the analytics page cancels its requests.
- Leaving the feedback page during a submission does not cancel it, because the API may already be saving it. Its result is simply not shown, and the form is empty on return.

## Workflow 5: End-to-end check (US4.1)

`<e2e_database>` stands for the real database name, which goes only in the two `.env` files. The check is done by hand with all three parts running. It uses its own local database, `<e2e_database>`, and nothing else uses that database. It never touches the development database or either API's test database. The root README lists these steps.

**Prepare**

1. Create the empty database `<e2e_database>`.
2. Write down the current `MYSQL_DATABASE` value in `submission-api/.env` and in `analytics-api/.env`, then set both to `<e2e_database>`. The person types any password into the `.env` files themselves. No `MYSQL_DATABASE` environment variable may be set in the terminals used, because it would override the `.env` value.
3. Run the submission API's create-schema command. Then confirm in the MySQL client that `<e2e_database>` now has an empty `feedback` table. The command's own message does not name the database, so the message alone is not proof.
4. Restart both APIs, so they read the new value, and start the UI.

**Check**

5. Open `http://localhost:3000`, not `http://127.0.0.1:3000`. The APIs allow only the first one; the browser treats the two as different origins.
6. Submit product "Phone X", a valid email, comment "End-to-end check" and rating 4. "Feedback submitted" appears.
7. Open Analytics. The first Recent entry is that feedback, rating 4, with no email, and the table shows "Phone X", count 1, average 4.0.
8. The browser console shows no CORS error.

**Before a repeat run**

9. Confirm in the MySQL client that the selected database is `<e2e_database>`, then empty only its `feedback` table.

**Afterwards**

10. Put both `MYSQL_DATABASE` values back to what was written down in step 2, and restart both APIs.

### UI address

The dev server always uses port 3000. If the port is in use on the address Vite uses, it stops with an error instead of moving to another port, where the APIs would refuse every call. A program holding the port on another local address, such as `127.0.0.1`, does not stop the start; this is a known limit.

## Display rules

- **Averages** are the API's text, unchanged. The UI never parses, rounds or reformats them.
- **Comments and product names** are always plain text. Line breaks in a comment are kept.
- **Long comments:** more than 200 code points are cut to the first 200, then back to the last space within them if there is one, and "…" is added.
- **Dates** use the browser's time zone, as "24 Dec 2026, 14:05", always with three-letter English months from a fixed list (Jan to Dec), not from the browser's formatter.
- **List announcement:** after each load, "Showing 4 feedbacks, High", "Showing 1 feedback, Recent", or "No feedback yet".

## Decisions made here

| # | Open detail | Decision | Why |
|---|-------------|----------|-----|
| FD1 | Base URL values | `http://127.0.0.1:8000` and `http://127.0.0.1:8001`, from two settings | The person's request. Both APIs listen on `127.0.0.1` only. |
| FD2 | A base URL is missing or invalid | Starting or building the UI stops with a clear error naming that setting. The rule is in "Base URL settings" below. | Otherwise calls would go to a wrong address and fail in a confusing way. |
| FD3 | Text sent to the API | Trimmed values | The API trims the same set, so what is saved is the same, and what was checked is what is sent. |
| FD4 | Focus after a section's "Try again" | The section's heading | The button disappears while loading, and the interaction specification says focus stays in the section. |
| FD5 | A followed link disappears with its page | Focus moves to the main area when the focused element is gone | Otherwise keyboard users lose their place (WCAG 2.4.3). Header links stay, so focus stays on them. |
| FD6 | "Ratings by product" is both the section heading and the table caption | The heading is visible; the caption is for screen readers only | Both are required, and showing the text twice adds nothing. |

| FD7 | Database for the end-to-end check | A separate local database, `<e2e_database>`, used only for that check | The person's decision (review R-01). |
| FD8 | Leaving the form while it is sending | Nothing is kept or shown; see "Known limits" | The person's decision (review R-02). |

### Base URL settings

- A valid base URL is `http` or `https`, a host and an optional port, and nothing else: no path, query, fragment, user name or trailing slash. So `http://127.0.0.1:8000` is valid and `http://127.0.0.1:8000/` is not.
- Both settings are checked each time the UI is started or built.
- Tests do not need `frontend/.env`. They use their own test values, so they run on a fresh checkout.
- The check itself has tests: a valid value, a missing value, a trailing slash, and each other part that is not allowed.

## Proposal for the lead

US4.1 says the end-to-end check runs "against the MySQL test database", and AC4.1.1 says "the test database is empty". Each API has its own test database, and a test run drops and recreates its table, so neither fits a check that needs one database shared by both APIs. Proposed wording: "a separate local database used only for the end-to-end check". This unit does not edit the story. What the check proves is unchanged.

## Known limits

- If the user leaves the form while it is sending, no result is shown and the typed text is gone. The feedback may or may not have been saved.
- A retry after a timeout can save the same feedback twice (requirements A9, accepted).
- The API answers used in tests are written by hand from the contract. The end-to-end check is what guards against drift (contract summary, "Known limits").
