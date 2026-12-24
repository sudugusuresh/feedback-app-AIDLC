<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-24T06:09:57Z — Q6=B (desktop only) and WCAG 2.1 AA reflow (1.4.10) pull apart at 400% zoom; resolved without changing the choice: below 1024px the dashboard columns stack, but phones stay untested and out of scope
- 2026-12-24T06:09:57Z — Q8=B routes need a router; React Router is named as the only added runtime library (option A said so explicitly, B implied the same mechanism); Code Generation adds it
- 2026-12-24T06:09:57Z — the browser-side field message texts are proposed here (FR1.2 only says "names the field and how to fix it"); API messages are still shown word for word when the API rejects a field
- 2026-12-24T06:09:57Z — the product count appears only from 80 characters, to keep the field quiet for normal names; the comment count is always shown (Q2=A)

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-24T06:09:57Z — no rough wireframes or user flow exist (classic plan has no Ideation); mockups were designed straight from requirements and stories, as the stage file allows

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-24T06:09:57Z — colour token values are starting points from accessible palettes, not measured here; Code Generation checks each pair and darkens any that miss its contrast target

- 2026-12-24T06:09:57Z — revision 1 at the person's request: the form's failure and retry rules and read-only fields came from them (R-01); the product count and Page not found screen were kept as approved additions (R-02); one screen-size statement now used in every file (R-05)

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
