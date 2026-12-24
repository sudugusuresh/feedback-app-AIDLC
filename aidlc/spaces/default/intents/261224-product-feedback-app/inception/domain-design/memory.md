<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-24T06:49:24Z — ProductRating and OverallRating modelled as derived read models owned by FeedbackAnalytics (identifier productKey / scope), referencing Feedback; never stored, so FR3.7 read-only holds
- 2026-12-24T06:49:24Z — US4.1 traced to every component on the end-to-end path, since no single block owns it

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-24T06:49:24Z — Q3=A named four UI blocks; a fifth, AppShell, holds the header, routes, / redirect and not-found screen that belong to neither page; flagged at the gate so the person can fold it in

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-24T06:49:24Z — Q2=B keeps each API's error shape separate; drift risk handed to Contract Design (pin the shape) and both API test suites (assert it, including 404/405)

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
