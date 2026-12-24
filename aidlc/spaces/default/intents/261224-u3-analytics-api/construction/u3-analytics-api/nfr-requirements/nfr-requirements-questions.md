# NFR Requirements Questions: u3-analytics-api (Feedback Analytics API)

Most targets for this unit are already set and are not asked again:
- each call answers within 1 second with up to 10,000 rows (NFR6);
- the database connect, read and write limits and the server lock wait (your instructions);
- 503 and 500 behaviour, CORS checks at start, and the local address and port 8001;
- logging only the error type and database error code;
- the `_test` guard;
- no login (requirements constraints).

These questions cover only what is still open.

## Q1. [Developer] How the 1-second target with 10,000 rows (NFR6) is proven

NFR6 says each API call finishes within 1 second with up to 10,000 feedback rows on a developer machine. The team's test strategy adds performance tests only when an NFR asks for them, and this one does.

A. An automated test in this unit's suite: it loads 10,000 rows into the test table, then calls each endpoint and fails if any call takes 1 second or more. (Recommended)
B. A manual check described in the README, with no automated test.
X. Other (please specify)

[Answer]: A

## Q2. [Developer] How the app reaches the database for each request

The app must recover by itself when the database comes back (BR6.3), and it runs locally with light traffic.

A. Open a new connection for each request and close it at the end. Simple, and recovery is natural because every request starts fresh. At local scale the cost is a few milliseconds. (Recommended)
B. Keep a small pool of open connections, checked before use and replaced when broken. Faster under load, but there is more to get right about recovery.
X. Other (please specify)

[Answer]: A

Changed at the approval gate (2026-12-24): the person first chose B, then changed it to A: "Remove the connection pool. Open one connection per request and close it afterwards, the same as Unit 2."

## Q3. [Developer] Which package versions to pin

You asked for Python 3.12+ and every package pinned in `requirements.txt`, following Unit 2's decisions where they apply.

A. Use exactly the versions Unit 2 pinned for every package both apps use (the web framework, server, database driver, cryptography, settings and test tools). Add pins only for packages this unit alone needs. (Recommended)
B. Pin the latest stable version of each package as of today, even where it differs from Unit 2.
X. Other (please specify)

[Answer]: A

## Q4. [Operations] The server's per-request access log

Your rule limits error logs to the error type and the database error code. Separately, the web server writes one line per request by default (client address, method, path and status). It holds no feedback text and no email, because every request here is a GET with at most a `filter` value.

A. Keep the access log on: it helps when checking the dashboard's calls locally, and it holds no personal data. If Unit 2's code turns it off, match Unit 2 instead. (Recommended)
B. Turn the access log off, so the only log lines are the error lines.
X. Other (please specify)

[Answer]: A

## Q5. [Developer] Follow-up to Q2: how the connection pool is built

Q2 chose a small pool. PyMySQL has no pool of its own, and Unit 2 opens one connection per request, so there is no Unit 2 pattern to follow.

A. A small pool written in the app with the Python standard library, and no new package. It keeps up to 5 idle connections. Each one is checked with a ping before use, and a broken one is thrown away and replaced by a new connection under the same time limits. When none is idle, a new connection is opened rather than waiting. After an error a connection is closed, not returned to the pool. (Recommended)
B. The DBUtils package (`PooledDB`), added and pinned in `requirements.txt`, set up with the same limits (5 idle, ping before use).
X. Other (please specify)

[Answer]: A

No longer applies: Q2 was changed to A at the approval gate, so there is no pool.
