<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-24T00:00:00Z — the pool (Q2 B, Q5 A) refines functional-spec WF5 step 1: each request gets its own connection, reused after a ping or new; recorded in tech-stack-decisions rather than editing the approved spec.
- 2026-12-24T00:00:00Z — averages use SUM and COUNT, divided as Decimal in Python, not AVG: MySQL AVG keeps 4 decimal places, which can flip a half-up tenth with thousands of rows (BR3.1).
- 2026-12-24T00:00:00Z — added a 9-second worst-case 503 budget (NFR6.6) so the pooled ping plus reconnect stays inside U1's 10-second timeout; NFR Design must fit the steps in it.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-24T00:00:00Z — connection pool instead of Unit 2's one connection per request: the person chose it (Q2 B), against the recommendation and the "follow Unit 2" default.
- 2026-12-24T00:00:00Z — reversed at the gate: the person removed the pool (Q2 now A, Q5 no longer applies). Back to one connection per request as in Unit 2. WF5 and BR6.3 already said this and were never changed, so the refinement note is removed from tech-stack-decisions. NFR6.6 is now three timed single-failure tests, with the multi-stall case recorded as a known limit.
- 2026-12-24T00:00:00Z — after approval, the person asked for R-08 to R-14 to be fixed. R-11 puts the literal 127.0.0.1 in .env.example. The project rule forbids connection details in committed configuration; the generic loopback is not a real detail, and the person asked for it explicitly.
- 2026-12-24T00:00:00Z — LOG_LEVEL added to the functional-spec WF6 settings table at the person's request (R-07); it works as in Unit 2.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
