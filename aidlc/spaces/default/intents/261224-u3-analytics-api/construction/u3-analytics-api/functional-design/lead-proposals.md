# Proposals to the lead: u3-analytics-api

From Dev Two, building u3-analytics-api. None of these changes is made to the shared plan files here. Work on this unit continues without waiting for an answer. If you accept them, please update the files named below in the shared plan.

## P1. Two clarifying notes for contract C2 (`contract-summary.md`)

Neither note changes a path, a field, a type or a status code. They pin down two things C2 leaves open:

- **`created_at` fraction:** trailing fractional zeros are dropped, up to six digits are kept, and no fraction is sent when it is zero. Examples: `2026-12-24T07:15:56.123456Z`, `2026-12-24T07:15:56.5Z`, `2026-12-24T07:15:56Z`. This fits C2's "up to microseconds". U1's mocks should not assume a six-digit fraction.
- **Repeated `filter`:** when `filter` is given more than once (for example `?filter=high&filter=low`), only the first value is used. It is validated as usual, so a bad first value still answers 400.

Suggested `info.version` for C2: 1.0 to 1.1 (clarification only).

## P2. U3's package name (`unit-of-work.md`, U3 implementation notes)

U3's Python package is `app`, matching Unit 2's layout, in place of `feedback_analytics`.

## P3. AC1.1.6 split (`unit-of-work-story-map.md`, "Stories that span units", US1.1)

AC1.1.6 says a repeat submission from the same email is saved and counted. Dev Two confirmed this split:

- U2 proves both rows are stored.
- U3 proves both rows are counted in the product's count and average.

Suggested addition to the US1.1 note: "U3 also owns the counting part of AC1.1.6: its tests insert two feedbacks from the same email for one product and prove both count toward the product's count and average."
