## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-27T09:16:33Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261227-u1-frontend-ui/construction/u1-frontend-ui/functional-design/functional-spec.md > Workflow 5: End-to-end check (US4.1), step 1 | The step asks for "the same empty database, set aside for this check" but does not say which database that is, how its table is created, or how the running APIs are pointed at it. The APIs run against `MYSQL_DATABASE`. The two existing test databases are separate, one per API, and each test run drops and recreates their table. US4.1 says the check runs against the test database. On a new empty database with no `feedback` table, the submission fails. | Decide which database the check uses, asking the person for its name. Then state the steps: create it, run the submission API's create-schema command against it, set `MYSQL_DATABASE` in both APIs to it, empty it before a repeat run, and restore the settings afterwards. | New |
| R-02 | Minor | aidlc/spaces/default/intents/261227-u1-frontend-ui/construction/u1-frontend-ui/functional-design/functional-spec.md > Workflow 4: Move between pages, leaving the feedback page during a submission | If the person opens Analytics while a submission is running and it then fails (API down, 5xx, rejected field or timeout), nothing is ever shown and the typed text is gone, so they can believe it was saved. The requirements and the interaction specification do not cover this case, and the choice is not listed under "Decisions made here". | Confirm this behaviour with the person and record it under "Decisions made here" or "Known limits". Keeping the result and typed text for the return visit would be a change of behaviour that needs the person's agreement. | New |
| R-03 | Minor | aidlc/spaces/default/intents/261227-u1-frontend-ui/construction/u1-frontend-ui/functional-design/functional-spec.md > Workflow 5: End-to-end check (US4.1), address `http://localhost:3000` | Both APIs allow only the origin `http://localhost:3000` by default, but the design does not say what happens when port 3000 is taken. Vite by default moves to the next free port, and then every submission shows "could not be submitted" and every section "Could not load". | State that the dev server is fixed to port 3000 and stops with an error when the port is in use. | New |
| R-04 | Minor | aidlc/spaces/default/intents/261227-u1-frontend-ui/construction/u1-frontend-ui/functional-design/functional-spec.md > Decisions made here, FD2 | "Malformed" is not defined. A trailing slash on a base URL gives paths such as `//api/feedback`, which the APIs answer with 404, so every submission shows "not confirmed" and every section fails. FD2 also does not say whether the tests need the two settings. A check placed in the Vite configuration would also stop `npm test` on a fresh checkout with no `frontend/.env`. | Define a valid value (`http` or `https`, host, optional port, no path, no trailing slash) and say whether tests run without `frontend/.env`. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261227-u1-frontend-ui/construction/u1-frontend-ui/functional-design/frontend-components.md > Field rules (FeedbackRules), "Email address shape" | "Ending in two or more letters" drops the condition in `shared/examples/README.md` that the whole part after the last dot is 2 or more letters. As worded, the email field would accept `name@company.co-uk` or `a@b.c0mm`, and none of the shared examples catches this. | Reword to "the part after the last dot is two or more letters and nothing else", and add a test in `frontend/` for `name@company.co-uk` in the email field, leaving `shared/examples/` unchanged. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261227-u1-frontend-ui/construction/u1-frontend-ui/functional-design/frontend-components.md > API integration points (ApiClient), cancel signal | "A cancelled call gives no result" conflicts with "ApiClient never throws to a page: every ending is one of the listed results". A developer cannot tell what a cancelled call returns, or how it is told apart from the 10-second timeout, which also stops the request. | State what a cancelled call returns (for example a "cancelled" value that pages ignore) and that it is never reported as timeout or could not load. | New |

### Validation Tool Results

No validation tools apply to this review. The traceability file was compared by hand with the stories: all 31 acceptance criteria of US3.1 to US3.7 and US4.1 are listed.

### Summary

The design matches the contract, the banner and field texts, and the shared example table, and can be built from. The main thing to settle before approval is which database the manual end-to-end check uses and how it is set up.
