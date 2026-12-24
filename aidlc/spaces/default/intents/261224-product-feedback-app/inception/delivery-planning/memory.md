<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

- 2026-12-24T08:00:00Z — the person gave the MySQL server and admin account in chat; kept out of every committed artifact and the audit details, to be written only to .env (project rule against hardcoding).

## Deviations
- 2026-12-24T08:00:00Z — the person chose one admin account for both apps and tests, replacing the read-only analytics user set at Units Generation; ADR-002, unit-of-work.md and contract C3 updated; U3 is read-only by code only.

## Tradeoffs
- 2026-12-24T08:00:00Z — the verification command is a script that Bolt 1 creates (greenfield, nothing runnable yet); it needs MySQL running and leaves the US4.1 manual check out.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
