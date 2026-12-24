# Reliability Requirements: u2-submission-api

**Inputs:** `inception/requirements-analysis/requirements.md` (FR2.6, NFR8, NFR9, A9); `construction/u2-submission-api/functional-design/rules.md` (BR4.3, BR4.4, BR5.1 to BR5.5, BR6.1) and `functional-spec.md` (W1, W2); `inception/contract-design/contract-summary.md` (C5 status codes, connect timeout).

**Availability:** no SLA. The app runs when the developer starts it. What matters is that a failure is reported clearly and the app recovers by itself.

| ID | Requirement | Target |
|----|-------------|--------|
| NFR9.1 | A failure to open a database connection, for any reason, a lost connection, or an insert past 3 seconds answers 503 in the standard shape. "Any reason" covers every exception raised while the connection is being opened, not only the driver's connection error (for example a wrong password, an unknown database, or a missing login library). Every other error answers 500 (BR5.1, BR5.2). | Tests: closed local port, wrong password and stalled insert (NFR6.3) each answer 503 within 8 seconds; a missing table answers 500 |
| NFR9.2 | Every 4xx and 5xx body is exactly `{message, errors}` (C5), including the framework's own 404, 405 and validation errors (BR5.5). | Tests check the shape on 404, 405, 422, 500 and 503 |
| NFR9.3 | The app starts without the database and recovers without a restart once the database is back (BR5.4, AC1.4.3). | Test on one app instance: point the port setting at a closed local port, POST gets 503; point it back at the test database, the same POST gets 201. Runs on Windows; MySQL itself is never stopped. |
| NFR9.5 | Never a partial row. After a lost connection or timed-out insert the feedback may or may not be saved, which requirements A9 accepts. The server never retries on its own (BR4.4). | Single-row atomic insert; test asserts no partial row |
| NFR8.1 | `created_at` is stored in UTC with microsecond precision, taken once after the connection opens and just before the insert (BR4.3). It never depends on the machine's local time zone. The time comes from a replaceable clock function, so tests never change the computer's time zone. | Test replaces the clock with a fixed UTC time and checks the stored value equals it; a second check confirms the default clock returns a UTC-aware time |
| NFR9.6 | The create-schema command is safe to run any number of times and never drops or changes an existing table or its rows (BR6.1, AC1.1.3). | Test runs it twice over existing rows |

**Backup and recovery:** none. The data is local and the app is a development tool (requirements A6, Out of Scope).
