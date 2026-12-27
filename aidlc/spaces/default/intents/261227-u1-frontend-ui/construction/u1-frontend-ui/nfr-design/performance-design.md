# Performance Design: u1-frontend-ui

How the UI meets NFR6.1 to NFR6.6 and the related result rules (NFR9.1 to NFR9.3).

**Inputs:** `performance-requirements.md`, `tech-stack-decisions.md`, `functional-spec.md`, `contract-summary.md`.

## One time limit per call (NFR6.1, NFR9.3)

Every call goes through one shared function in ApiClient.

1. It starts a 10-second timer and the request together.
2. The timer covers everything up to the end of reading the body. It is always cleared when the call ends.
3. Two things can stop a call early: the timer, or the page cancelling it. Whichever happens first decides the result. The timer gives `timeout`; the page gives `cancelled`.
4. The function stops waiting as soon as either happens. It does not rely on the network layer to report the stop, so a body that never finishes still ends at 10 seconds.

The function records which of the two happened and never guesses it from the error's name. Both look the same as errors, so guessing could show a cancelled call as a timeout.

## Turning an answer into a result (NFR9.1, NFR9.2)

| Call | Checked in this order |
|------|-----------------------|
| submission | timeout; no answer → could not submit; 201 → success; 5xx → could not submit; 422 in the agreed shape → field errors; anything else → not confirmed |
| analytics | cancelled or timeout; no answer, not 200 or wrong shape → could not load; otherwise data |

The body is read only for a 422 on submission and for a 200 on analytics. A 201 with an empty body and a 5xx with an HTML page therefore never cause an error.

## Sending no more than needed (NFR6.2 to NFR6.5)

| Rule | Design |
|------|--------|
| Three analytics requests start together | They are started one after another in the same step, without waiting for any answer |
| A filter change reloads only the list | The rating and the table keep their own state and are not touched |
| The latest filter wins | Each list request has its own cancel handle and is remembered as the current one. An answer is used only if its request is still the current one |
| One request per submit | A flag held outside the screen state is set before the request starts, so a second click in the same instant already sees it. It is cleared when the result arrives |
| No automatic retry | ApiClient sends each request once and has no retry code. "Try again" starts a new call |

React's development mode starts and stops each page once extra. On the analytics page this shows as three cancelled requests in the browser tools before the real ones. It does not happen in a build and never affects a submission.

## Showing the wait (NFR6.6)

The loading or sending state is set in the same step that starts the request, so the text appears at once. A section that reloads keeps its height, at least 120 px, so the page does not jump.

## Not used, and why

- **Caching:** the page must show current data, and the API runs on the same machine.
- **Splitting the code into parts loaded later:** two small pages with three packages do not need it.
