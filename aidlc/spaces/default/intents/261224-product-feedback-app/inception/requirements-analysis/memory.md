<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-24T05:15:06Z — Read "ties show newest first" as applying to all three filters, with a hidden final tiebreak on record ID (newest insert first) so equal created timestamps still order deterministically; the person confirmed the rule as written (Q2=A), so the ID tiebreak is recorded as an assumption, not a new rule.
- 2026-12-24T05:15:06Z — Read "overall rating across all products" as the mean of every individual rating (weighted by feedback count), not the mean of product averages; stated in Q5's context and confirmed implicitly with Q5=A.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-24T05:15:06Z — Settled several corner-checklist conditions (double submit, missing filter value, DB unavailable, comment rendered as text, UTC timestamps, local-scale performance) as requirements or assumptions instead of more questions; each is correctable at the gate.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-24T05:15:06Z — Whether Units 2 and 3 ship as one FastAPI app or two services is left to Units Generation; exact endpoint paths and payload shapes to Contract Design.
