# Project-Level Rules

> Project-specific specialisation and corrections. Loaded after `org.md` and
> `team.md` as strict-additive guidance.
> Populated by practices-discovery and the self-learning loop.
>
> Use sparingly: most teams don't need a project layer. Reach for it
> only when this specific project needs stable, durable guidance beyond the
> team practice (for example, package-specific release checks or an additional
> regression suite for a legacy component).

## Way of Working

<!-- Project-specific specialisation. Example: -->
<!-- This monorepo requires package-scoped branch names and a package owner -->
<!-- review in addition to the team's normal merge policy. -->
<!-- A project that merges into another branch than team.md names says so on its own line, read before team.md's: -->
<!-- - **Integration branch**: develop -->

## Walking Skeleton

<!-- Project-specific specialisation. Example: -->
<!-- The walking skeleton must exercise the legacy service adapter as well -->
<!-- as the new service boundary. -->

## Testing Posture

<!-- Project-specific specialisation. -->

## Guard Policy

<!-- Project-specific. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

<!-- Project-specific specialisation. -->

## Code Style

<!-- Project-specific specialisation. -->

## Tech Stack

<!-- Technology choices locked for this project. -->

## Decided

<!-- Decisions made in earlier stages that should not be re-asked. -->
<!-- Format: DECIDED: [decision] (Stage [slug], [date]) -->

## Scope Overrides

<!-- Custom scope rules for this project. -->

## Forbidden

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - NEVER [behavior] (affirmed [date]) -->
<!-- Example: - NEVER throw exceptions across service layer boundaries (affirmed 2026-05-17) -->

- NEVER hardcode MySQL connection details (host, port, user, password, database name) in source code, committed configuration, tests, or documentation. (affirmed 2026-12-24)

- NEVER commit a `.env` file to the repository. (affirmed 2026-12-24)

- NEVER let the React frontend access the database directly; it uses only the backend APIs. (affirmed 2026-12-24)

## Mandated

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - ALWAYS [behavior] (affirmed [date]) -->
<!-- Example: - ALWAYS use Result<T,E> for fallible operations in service layer (affirmed 2026-05-17) -->

- ALWAYS read the MySQL connection details from a `.env` file that is excluded from version control. (affirmed 2026-12-24)

- ALWAYS ask the person for the MySQL connection details when they are first needed, rather than inventing or assuming values. (affirmed 2026-12-24)

- ALWAYS configure CORS on the FastAPI services so the React frontend can call the APIs. (affirmed 2026-12-24)

- ALWAYS ship automated tests for each of the three units. (affirmed 2026-12-24)

- ALWAYS document the steps to run every unit, and its tests, locally. (affirmed 2026-12-24)

## Corrections

<!-- Project-specific corrections from human feedback. -->
<!-- Format: NEVER/ALWAYS [behavior] (learned [date]) -->
- ALWAYS apply a reviewer's suggested fixes only when they add no feature and change no scope; when a fix would add a feature or change scope, ask the person first. (learned 2026-12-24) <!-- cid:261224-product-feedback-app:user-stories:2dfd4ad7661bc9c635455d7e1b4266c89d7276a38a8083475c0bc0ae27bc9cb5 -->
