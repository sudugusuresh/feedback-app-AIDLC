<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-24T08:44:24Z — upstream (requirements, stories D1-D6, components, contract C1/C3/C4/C5) already settles nearly all of U2; asked only 4 open corners (letter set, email shape, product-key normalization, Content-Type) and listed 7 defaults under "Settled without a question" for the builders.
- 2026-12-24T08:44:24Z — answers: ASCII letters only in both email rules (Q1 A); email format = FR6.4 shape on the whole value (Q2 A); product_key exactly as FR6.1, no Unicode normalization (Q3 B); only application/json accepted, else 422 with the existing body message (Q4 A). No contradictions found.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-24T08:44:24Z — 503/500 message follows contract C5 ("Feedback could not be saved, try again later.", capitalised) rather than the lower-case wording in AC1.4.1; the contract is the source of truth for answer texts.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-24T08:44:24Z — the top-level `message` for a field-error 422 is not pinned by contract C5; chose "Some fields need fixing." (BR3.8). U1 ignores it (it maps by status and errors), but the interaction spec may have a preferred sentence; check at Code Generation.
