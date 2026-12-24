# Risk and Sequencing Rationale: Product Feedback Application

A **Bolt** is one build pass over a piece of the work, ending in something that runs and is tested.

## Why this order

- **The order is the person's own, and it is the only one the dependencies allow** (`unit-of-work-dependency.md`):
  - U3 needs U2's table and `shared/schema.sql`.
  - U1 needs U2's shared examples, and is built against both API contracts.
- **The plan follows that order:** b1-submission-api, then b2-analytics-api, then b3-frontend-ui. Nothing deviates from it.
- **No scoring model.** No formal score, such as WSJF (Weighted Shortest Job First: value and urgency divided by size), is used, because there is no choice of order left to rank.
- **No walking skeleton.** A walking skeleton (Cockburn's thin first slice through every part) is not used. The team practices are skeleton-off, and the contracts were agreed before any code instead.

## Risk-first inside each Bolt

The person chose to tackle the MySQL setup first (Q2 = B). Inside each API Bolt, the order is:
1. the `.env` settings;
2. the README SQL script;
3. the schema file;
4. the test-database guard;
5. the 5-second connect timeout.

All of these are proven before any endpoint. This follows Cohn's advice to retire the riskiest unknowns first.

| Risk | Why it matters | How the plan tackles it |
|------|----------------|-------------------------|
| Tests touch the development database | Data loss on the person's server | Separate test databases. The test setup stops with an error when the main and test settings name the same database. Proven first in Bolts 1 and 2. |
| Connection details leak into git | A project rule; root credentials | Details only in uncommitted `.env` files, which are listed in `.gitignore` before any code. `.env.example` holds placeholders. The questions file and the audit trail do not record them. |
| The analytics API writes with root rights | The person chose one admin account, so the database no longer blocks writes | U3 is read-only through its code alone: no write endpoint, SELECT only, and tests check 405 on every write method (ADR-002). |
| The browser and the API disagree on a check | Different messages, or a save the form expected to fail | The shared example files are built in Bolt 1 and reused by Bolt 3. One whitespace set is defined in C1. |
| The UI mocks drift from the real API | The UI passes its tests but fails for real | Accepted for version 1. The manual end-to-end check in Bolt 3 is the guard (contract known limit). |
| MySQL is slow or down | The UI shows the wrong banner, or a late save is followed by a double save | 5-second connect timeout and 503, under the UI's 10 seconds. A double save is accepted (A9). |
| MySQL older than 8.0.16 | The rating CHECK is ignored | The API checks the rating anyway, and the README states the version note (ADR-008). |
