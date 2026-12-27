# Monitoring Design: u1-frontend-ui

There is no monitoring service, because the UI runs on one machine for one person who sees every failure on screen. No requirement asks for one.

**Inputs:** `performance-design.md`, `security-design.md`, `logical-components.md`, `functional-spec.md`, `contract-summary.md`.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|--------|--------|-----------|----------------|
| Test result | `npm test` | all pass | Shows the behaviour still holds |
| Coverage | `npm run coverage` | none; reported only | Team practice (NFR4.4) |
| Time of an API call | browser network tab, when looking into a problem | the UI gives up at 10 seconds | NFR6.1 |

## Alerts

| Alert | Condition | Severity | Routes to |
|-------|-----------|----------|-----------|
| Banner on the form | a submission fails or times out | visible error | the person using the page |
| Section message | an analytics call fails or times out | visible error | the person using the page |
| Error at start or build | a base URL setting is missing or invalid, or Vite finds the port in use | stops | the terminal |

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|-----|------------|--------------------|
| None | None | No service runs for others, so no availability target applies |

## Logs & Tracing

- The UI writes no log of its own and never writes typed values to the console (NFR3.5).
- To look into a failed call, use the browser's network tab. It shows the address, the status and any CORS error, but also the typed email in the request, so do not share a capture of it.
- The API consoles show their own errors, as the root README describes.
