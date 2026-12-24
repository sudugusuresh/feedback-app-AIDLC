# NFR Design Questions: u3-analytics-api (Feedback Analytics API)

The approved NFR Requirements already settle almost every design choice, and these are not asked again:
- **Connections:** one connection per request, with the agreed time limits.
- **Error mapping:** the 503 and 500 rules, using the same connect-phase rule and MySQL codes as Unit 2.
- **CORS:** the CORS layer with the error middleware inside it.
- **Settings and logging:** settings load when the app module is imported, logging follows Unit 2's pattern, and `LOG_LEVEL` is set as in Unit 2.
- **Read-only proof:** statement capture at `Connection.query`.
- **Stub servers:** written with the standard library's `socket` module, each recording the step it reached.
- **Products query:** reads one row per feedback and groups the rows in Python.
- **No pool, no cache, no metrics.**

One choice is still open.

## Q1. [Developer] How many endpoints each slow failure test calls

These tests each wait for a real time limit:
- silent greeting: a 3-second wait;
- stalled query: a 3-second wait;
- lock wait (1205): a 2-second wait.

All three endpoints share the same connection and error code, and differ only in their message.

A. Run each slow case once, on one endpoint (`/api/analytics/overall`). Check each endpoint's own 503 message with the fast closed-port case, which is refused at once. This adds about 8 seconds to each test run. (Recommended)
B. Run every slow case on all three endpoints. This adds about 24 seconds to each test run.
X. Other (please specify)

[Answer]: A
