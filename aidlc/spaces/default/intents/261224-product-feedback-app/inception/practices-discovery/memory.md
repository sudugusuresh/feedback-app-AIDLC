<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

- 2026-12-24T04:47:29Z — kept discovered-rules to the person's stated constraints only; out-of-scope features (login, roles, edit/delete, cloud deploy) left to requirements-analysis rather than promoted as permanent NEVER rules

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-24T04:47:29Z — replaced org.md Deployment default (deploy on merge to staging, gated prod) with local-only running; the person put cloud deployment out of scope

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-24T05:05:18Z — kept unasked lead-draft conventions (.env.example, idempotent schema script, no e2e tests, no pre-commit hook) in team-practices as low-risk defaults; flagged in evidence.md as changeable at the gate

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-24T04:47:29Z — .gitignore has no .env entry yet; confirm Construction adds it so the never-commit-.env rule is enforceable
