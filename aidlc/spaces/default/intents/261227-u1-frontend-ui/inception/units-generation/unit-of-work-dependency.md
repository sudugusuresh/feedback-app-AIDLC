# Unit Dependencies: Product Feedback Application

This file describes the dependency map only: what depends on what. Delivery Planning chooses the order of work through it.

## Dependency edges

| Unit | Depends on | Why |
|------|-----------|-----|
| U2 u2-submission-api | none | It owns the table, `shared/schema.sql` and `shared/examples/` |
| U3 u3-analytics-api | U2 | Its queries and its tests rely on `shared/schema.sql`, which U2 creates (ADR-002) |
| U1 u1-frontend-ui | U2, U3 | Its FeedbackRules tests read `shared/examples/` from U2, and its ApiClient calls both APIs, whose contracts it is built against. The person set this edge in the request |

The map has no cycles.

```mermaid
graph LR
  U3[U3 u3-analytics-api] -->|shared/schema.sql| U2[U2 u2-submission-api]
  U1[U1 u1-frontend-ui] -->|shared/examples and POST contract| U2
  U1 -->|GET contracts| U3
```

<!-- Text fallback: U3 depends on U2 through shared/schema.sql. U1 depends on U2 (shared examples and the POST contract) and on U3 (the GET contracts). U2 depends on nothing. -->

## Integration points

| From | To | Kind | What crosses |
|------|----|------|--------------|
| U3 | U2 | shared data | the MySQL `feedback` table and its definition file `shared/schema.sql`; no code |
| U1 | U2 | HTTP API (sync) | POST one feedback; standard error shape |
| U1 | U3 | HTTP API (sync) | GET product ratings, overall rating, and the feedback list; standard error shape |
| U1 | U2 | shared test data | `shared/examples/*.json`, read by the Vitest suite |

The exact paths, shapes and the error shape are pinned in Contract Design, before U1 is built (team practices).

## Parallel development

- Every pair of units is joined by an edge, so no two units are independent of each other, and there is no set of units that can be built at the same time.
- Once the contracts are agreed in Contract Design, U1's code does not need U3's code to pass its tests, because its tests mock the APIs. The U1 to U3 edge is kept because you asked for it in the request.

## Unit edge block

```yaml
units:
  - name: u2-submission-api
    kind: service
    depends_on: []
  - name: u3-analytics-api
    kind: service
    depends_on: [u2-submission-api]
  - name: u1-frontend-ui
    kind: ui
    depends_on: [u2-submission-api, u3-analytics-api]
```
