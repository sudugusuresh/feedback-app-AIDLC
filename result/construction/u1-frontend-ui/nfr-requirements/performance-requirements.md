# Performance Requirements: u1-frontend-ui

The UI runs on one developer machine for one person. The API speed target in NFR6 (each call within 1 second with 10,000 rows) belongs to the two APIs. The UI's part is to add no avoidable waiting and to stay clear while it waits.

**Inputs:** `functional-spec.md`, `requirements.md` (NFR6, A7, A9), `contract-summary.md`.

## Requirements

| ID | Requirement | Target | How it is checked |
|----|-------------|--------|-------------------|
| NFR6.1 | Each API call has a time limit covering the whole answer, body included | 10 seconds, then the timeout result | Test with a controlled clock, for the submission and an analytics call; one test where the body never finishes |
| NFR6.2 | The three analytics requests start together, not one after another | all three sent before any answer arrives | Test |
| NFR6.3 | A filter change reloads only the feedback list | exactly 1 new request per change | Test |
| NFR6.4 | One accepted submit sends one request, even on a fast double click | exactly 1 request | Test |
| NFR6.5 | Nothing is sent again without the person asking | 0 automatic retries | Test: after each failed result, the number of requests stays at 1 |
| NFR6.6 | A waiting section or form says so at once | "Loading…" or "Submitting…" shown from the moment the request starts | Test |

## Not set here

- **Page load time and bundle size:** no upstream requirement sets a target, and the app is served from the same machine. The build prints the bundle size; it is not a pass or fail check.
- **Load and scale:** one person, at most 10 feedback cards on screen, and one table row per product. No paging or virtual scrolling is needed.
