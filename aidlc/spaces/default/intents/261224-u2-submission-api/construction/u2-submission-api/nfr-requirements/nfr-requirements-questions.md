# NFR Requirements Questions: u2-submission-api (Feedback Submission API)

The quality targets for this unit are already set upstream:
- NFR1 to NFR10 in `requirements.md`, for example each call within 1 second with up to 10,000 rows, local run only, and no rate limiting (A5);
- the contract's timeouts: a 5-second connect, plus the 3-second insert limit set at Functional Design, inside the UI's 10 seconds;
- the security rules: `.env` only, CORS from configuration, bound parameters, no personal data in logs.

What remains open is the exact toolchain. These questions are about your machine and how the project is set up, so they are yours to answer.

## Q1. [Developer] Python version

The unit runs in its own virtual environment on your machine (team practices). Which Python version should `submission-api/pyproject.toml` require? The version also decides which language features and library versions can be used.

A. Python 3.12 or newer. (Recommended: current, widely installed, and supported by every library this unit needs.)
B. Python 3.11 or newer, for a machine that has an older Python.
C. Python 3.13 or newer.
X. Other (please specify)

[Answer]: A

## Q2. [Developer] MySQL driver

The API, the create-schema command and the tests all talk to MySQL through one library. It must support bound parameters (NFR3), a 5-second connect limit and a 3-second limit on the insert (BR4.4, BR5.1).

A. PyMySQL, opening one connection per request. It is pure Python, so there is nothing to compile on Windows. It has separate connect, read and write timeouts, so both limits map directly. A connection per request also gives recovery without a restart (BR5.4). (Recommended: the fewest moving parts at local scale.)
B. mysql-connector-python (Oracle's official driver), opening one connection per request. Also pure Python. Its timeout settings fit the separate connect and insert limits less directly.
C. SQLAlchemy Core with PyMySQL underneath, and a connection pool. It adds pool handling and a larger dependency, which local scale (NFR6) does not need, and the pool must be set up to drop dead connections so BR5.4 still holds.
X. Other (please specify)

[Answer]: A

## Q3. [Developer] How dependency versions are fixed

There is no CI, so "works from a clean checkout" (NFR5) depends on which library versions `pip install` picks on each machine.

A. Exact versions (`==`) for every direct dependency in `pyproject.toml`, updated on purpose in a pull request. (Recommended: every machine installs the same versions, so a README step that worked once keeps working.)
B. Compatible ranges (for example `~=0.115`), so patch releases install automatically.
C. Compatible ranges in `pyproject.toml`, plus a committed `requirements.lock` file with exact versions, generated with pip-tools, that the README installs from.
X. Other (please specify)

[Answer]: A

> Changed at the NFR Requirements gate (R-02): direct dependencies are listed in `requirements.in`, and every package, direct and indirect, is pinned with `==` in `requirements.txt` (see tech-stack-decisions.md).

## Settled without a question

Unless you say otherwise, I will write these as requirements:
- **Request handling:** plain synchronous endpoints. At local scale one blocking database call per request is well within NFR6 (1 second with up to 10,000 rows).
- **Logging:** plain text to the console, with the level set in `.env` (default `INFO`). Each error line gives the request path, the error type and the database error number and message, with no password and no feedback content (BR5.3).
- **Performance check:** the test suite times one submission against a test table seeded with 10,000 rows and expects it to finish within 1 second (NFR6).
- **MySQL:** version 8.0.16 or newer, for the rating CHECK (ADR-008), with the `utf8mb4` character set.
- **No new security controls:** no login, no rate limiting, no request size limit (A5 and Functional Design). Security rests on CORS from configuration, `application/json` only, bound parameters, secrets kept in `.env`, and no internal details in answers.
