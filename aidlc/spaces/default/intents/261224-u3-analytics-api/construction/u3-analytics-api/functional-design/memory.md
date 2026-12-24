<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-24T11:12:02Z — Q3 = B (first filter value wins) read together with C2's "any other value gives 400"; the first value is still validated, so ?filter=bad&filter=high answers 400.
- 2026-12-24T11:12:02Z — The person's "503 when a connection ... times out" extends C5's 503 row (connect timeout, lost connection) to read timeouts too; written into BR5.4.
- 2026-12-24T11:12:02Z — The 400 message text for an unknown filter was not pinned by the contract beyond "lists recent, high and low"; set to "Unknown filter. Use one of: recent, high, low." in BR2.2.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-24T11:12:02Z — Python package will be named app, not feedback_analytics as unit-of-work.md says, because the person asked to match Unit 2; recorded for Code Generation.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
