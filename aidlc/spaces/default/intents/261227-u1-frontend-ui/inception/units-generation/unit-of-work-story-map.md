# Story Map: Product Feedback Application

Each story is mapped to the units that build part of it. A unit named on a row traces that row's acceptance criteria in its Functional Design. Where a row names more than one unit, "Stories that span units" below says which criteria each unit owns.

| Story | Unit ID | Directory | Notes |
|-------|---------|-----------|-------|
| US1.1 | U2; U3 | u2-submission-api; u3-analytics-api | Save a valid feedback; U3 proves the saved text comes back unchanged (AC1.1.5) |
| US1.2 | U2 | u2-submission-api | Reject missing or blank fields |
| US1.3 | U2; U3 | u2-submission-api; u3-analytics-api | Reject invalid values; creates `shared/examples/`; U3 proves long and emoji text comes back intact (AC1.3.5) |
| US1.4 | U2 | u2-submission-api | Database errors and the table (`shared/schema.sql`, create-schema command) |
| US2.1 | U3 | u3-analytics-api | Product-wise ratings |
| US2.2 | U3 | u3-analytics-api | Overall rating |
| US2.3 | U3 | u3-analytics-api | Filtered list of 10, no email |
| US2.4 | U3; U2 | u3-analytics-api; u2-submission-api | Read-only and error answers; the 404 and 405 parts of AC2.4.3 that the submission app answers belong to U2 |
| US3.1 | U1 | u1-frontend-ui | Feedback page and submit |
| US3.2 | U1 | u1-frontend-ui | Browser-side checks (FeedbackRules) and field messages (FeedbackForm) |
| US3.3 | U1 | u1-frontend-ui | Success and failure banners |
| US3.4 | U1 | u1-frontend-ui | Overall rating and product table |
| US3.5 | U1 | u1-frontend-ui | Filter and feedback list |
| US3.6 | U1 | u1-frontend-ui | Section states and Try again |
| US3.7 | U1 | u1-frontend-ui | Header, routes and Page not found |
| US4.1 | U1; U2; U3 | u1-frontend-ui; u2-submission-api; u3-analytics-api | README run steps; each unit adds its own section, and U1 writes the end-to-end steps |

Reached through: every story is reached through a `service` or `ui` unit that builds its endpoint or screen, so no row needs a separate answer.

## Stories that span units

- **US1.1 and US1.3:**
  - U2 owns every criterion and proves what is stored by reading its own test table.
  - U3 owns the read-back part of AC1.1.5 and AC1.3.5: its tests insert those same values into its test table and prove the analytics answer returns them unchanged (quoted and SQL-looking text, 1000 emoji).
  - The stories are not reworded.
- **US2.4:**
  - U3 owns AC2.4.1, AC2.4.2, and the parts of AC2.4.3 for write methods (405) and its own 404.
  - U2 owns the part of AC2.4.3 for a 404 on its app and a 405 for GET on the submission endpoint.
  - Both apps answer in the standard error shape.
- **US4.1:**
  - Each unit writes its own README section (setup, run, tests) in its own pull request.
  - U2 and U3 also own the CORS settings that AC4.1.3 relies on.
  - U1 owns AC4.1.1 to AC4.1.3 and writes the end-to-end steps, because it is the unit that depends on both APIs. The manual end-to-end check passes only once all three are merged.

## Screens and controls in the mockups

Every screen and control in the refined mockups is built by U1, as listed in `unit-of-work.md`:
- M1 to M5: the feedback page and its states;
- M6 to M8: the analytics page and its states;
- M9 and RM8a: the shell and Page not found.

The submission endpoint is built by U2. The three analytics endpoints are built by U3.

## Implementation order within each unit

The order of the units is chosen in Delivery Planning. Within each unit, every layer is implemented first and then its tests are written and run (test-after).

- **U2:**
  1. `shared/schema.sql` and the create-schema command (US1.4);
  2. the shared example files (US1.3);
  3. checks and the save path (US1.1, US1.2, US1.3);
  4. error answers (US1.4, US2.4);
  5. its README section (US4.1).
- **U3:**
  1. product ratings (US2.1), plus the read-back checks for AC1.1.5 and AC1.3.5 (US1.1, US1.3);
  2. overall rating (US2.2);
  3. the filtered list (US2.3);
  4. read-only and error answers (US2.4);
  5. its README section (US4.1).
- **U1:**
  1. FeedbackRules (US3.2);
  2. ApiClient;
  3. FeedbackForm (US3.1, US3.3);
  4. AnalyticsDashboard (US3.4, US3.5, US3.6);
  5. AppShell, routes, tab titles and headings (US3.7);
  6. its README section and the end-to-end steps (US4.1).

## Coverage check

- All 16 stories are assigned (US1.1 to US1.4, US2.1 to US2.4, US3.1 to US3.7, US4.1).
- Every unit has rows: U1 has 8, U2 has 6, and U3 has 7.
