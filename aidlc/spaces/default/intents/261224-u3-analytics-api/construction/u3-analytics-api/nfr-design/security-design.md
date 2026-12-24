# Security Design: u3-analytics-api

**Inputs:**
- `nfr-requirements/security-requirements.md` (NFR1.1 to NFR1.7, NFR2.1 to NFR2.3, NFR3.1 to NFR3.6, NFR4.4, the database account note, and the accepted DNS-rebinding risk);
- `nfr-requirements/observability-requirements.md` (NFR9.13);
- `functional-design/functional-spec.md` (WF6, WF7) and `rules.md`;
- `inception/contract-design/contract-summary.md` (CORS rules, C5).

## Trust boundaries

```mermaid
flowchart LR
  subgraph Browser
    UI[React app - configured origin]
    Other[Any other web page]
  end
  subgraph Machine["Developer machine (127.0.0.1 only)"]
    API[Analytics API :8001]
    DB[(MySQL - admin account, shared with Unit 2)]
  end
  UI -- GET, CORS allowed --> API
  Other -. GET, no CORS allow header .-> API
  API -- one SELECT per request --> DB
```

Text version:
- The API listens only on 127.0.0.1:8001.
- Only the configured origins get CORS allow headers. Other pages may send requests, but their browser cannot read the answers.
- The API reaches MySQL with the shared admin account, and only `SELECT` statements are sent.

## Controls

| Threat | Control | Where | Requirement |
|--------|---------|-------|-------------|
| Secrets in git | Settings come only from `analytics-api/.env` and the environment. `.gitignore` excludes `analytics-api/.env`. `.env.example` holds placeholders, plus the generic host `127.0.0.1`. | `settings.py`, `.gitignore` | NFR1.1, NFR1.2 |
| `${...}` read as a reference to another variable | `dotenv_values(path, interpolate=False)` | `settings.py` | NFR1.3 |
| A secret shown on a refused start | The loader checks every setting before building `Settings`. Each check raises `SettingsError("Setting <NAME> <what is wrong>.")` with no value in the message. A conversion that could echo the value, such as `int(port)`, is wrapped and re-raised `from None`. That drops the chained exception, whose message would quote the value. Python's traceback shows source lines, not local variables, so no value appears in it. | `settings.py` | NFR1.3, NFR9.13 |
| Personal data or secrets in logs | Every log call passes only the method, the path, the status, the class name and the MySQL code. Exception objects and request values are never logged. | `errors.py` | NFR1.4 |
| Access from the network | Only the documented start command, `--host 127.0.0.1 --port 8001`, enforces this. The app cannot check it. | README | NFR1.6 |
| Another site reading the answers | `CORSMiddleware(allow_origins=settings.cors_origins, allow_methods=["GET", "OPTIONS"], allow_credentials=False)`. An unconfigured `Origin` gets no allow header. | `main.py` | NFR2.1, NFR2.3 |
| A misconfigured origin | `settings.py` reads `CORS_ORIGINS` as entries separated by commas, each trimmed of spaces. It refuses to start, with a message naming `CORS_ORIGINS` and never its value, when: <ul><li>the list is empty;</li><li>an entry is `*`;</li><li>an entry is not a plain origin.</li></ul> An entry is a plain origin only when `urllib.parse.urlsplit` shows all of the following: <ul><li>the scheme is `http` or `https`;</li><li>the host is not empty;</li><li>the port is absent, or is a whole number from 1 to 65535 (reading `.port` can raise `ValueError`; that is caught and re-raised `from None`);</li><li>there is no user name or password;</li><li>the path is empty (not even `/`), and there is no query and no fragment;</li><li>the entry contains no `*`.</li></ul> A pattern is not used on its own. | `settings.py` | NFR2.1 |
| Error answers without CORS headers | The error-catching middleware sits inside `CORSMiddleware`. 400, 404, 405, 500 and 503 answers all pass back out through the CORS layer. | `main.py` | NFR2.2 |
| SQL injection | Every statement is a module constant. The `filter` value only chooses one of three fixed `ORDER BY` strings, and anything else gets 400 before a connection is opened. | `storage.py`, `analytics.py` | NFR3.1 |
| Internal details in answers | Every error body is built from fixed messages, `{message, errors: []}`. | `errors.py` | NFR3.2 |
| Email exposure | No statement names `email`. The answer models declare exactly the contract's fields. The shape tests compare each answer's keys with that exact set. | `storage.py`, `models.py` | NFR3.5, BR4.1 |
| API description pages exposed | `docs_url=None`, `redoc_url=None`, `openapi_url=None` | `main.py` | NFR3.6 |
| Text altered or turned into markup | Stored text is returned exactly as stored, with no escaping. The UI shows it as plain text. | `analytics.py` | NFR3.3 |
| Damage to data | The app sends only `SELECT` statements. The admin account could write, so the read-only proof below is the only guard. | `storage.py`, tests | NFR3.4 |
| Tests on the wrong database | The `_test` guard runs before anything is dropped or created. | `tests/conftest.py` | NFR4.4 |
| Code borrowed from Unit 2 | The app imports nothing from `submission-api`, and nothing in `shared/` is changed. | review | NFR1.7 |

## Read-only proof (NFR3.4)

- **Capture point:** a pytest fixture wraps `pymysql.connections.Connection.query` at class level. It applies to every endpoint test, and the wrapper records each SQL string and then calls the original. `Cursor.execute`, `callproc` and `init_command` all pass through it.
- **Capture only while the app handles a request:** the wrapper records only while a flag is set. The flag is set by a small middleware that the test fixture adds inside the app, at the start of each request, and cleared when the request ends. FastAPI runs a plain `def` route in a worker thread, so a shared counter, guarded by a lock, keeps it correct across threads. As a result, statements from test setup are never recorded, even if they run during a test: the table setup, the row inserts, the second connection in the lock test, and the table recreation.
- **Checks:** after each endpoint test, every captured statement must pass all of these:
  - **Allowed kinds:** after trimming and ignoring case, the statement is either the exact allowed `SET SESSION lock_wait_timeout = 2, innodb_lock_wait_timeout = 2`, or a `SELECT`.
  - **Exact text for each endpoint:** the `SELECT` equals that endpoint's fixed statement, with whitespace collapsed. So its column list is exactly the one in performance-design.md (NFR6.3):
    - products: `id, product, product_key, rating, created_at`;
    - overall: `COUNT(*), COALESCE(SUM(rating), 0)`;
    - feedback: `id, product, rating, comment, created_at`, and it ends with `LIMIT 10` (NFR6.4).
  - **No select-all:** it does not contain `SELECT *`. The test looks for the token `*` right after `SELECT`, ignoring case and whitespace. `COUNT(*)` is allowed.
  - **Forbidden words:** none of these words appear, matched as whole words with `\b` boundaries and ignoring case: `email`, `INSERT`, `UPDATE`, `DELETE`, `REPLACE`, `CREATE`, `ALTER`, `DROP`, `TRUNCATE`, `GRANT`, `LOCK`, `CALL`. With whole-word matching, `created_at` does not match `CREATE`, and `lock_wait_timeout` does not match `LOCK`, because `_` counts as a word character.
- **One statement per request:** each request sends exactly one data statement (NFR6.3).
- **The checks are tested:** the checker itself has a unit test with known bad statements (`SELECT *`, `SELECT email`, `DELETE`) and known good ones (`COUNT(*)`, `created_at`), so a weak checker cannot pass silently.
- **Not covered:** the driver's protocol commands (the login, the character set, autocommit, ping and close) do not go through `query`, so the proof does not cover them, as the requirement says.

## CORS settings tests (NFR2.1)

| `CORS_ORIGINS` value | Expected |
|----------------------|----------|
| (empty) | refused |
| `*` | refused |
| `http://localhost:3000/` (trailing slash) | refused |
| `http://localhost:3000/app` (path) | refused |
| `localhost:3000` (no scheme) | refused |
| `ftp://localhost` (wrong scheme) | refused |
| `http://:3000` (no host) | refused |
| `http://localhost:abc` (port not a number) | refused |
| `http://localhost:99999` (port out of range) | refused |
| `http://user@localhost:3000` (user name) | refused |
| `http://localhost:3000?x=1`, `http://localhost:3000#x` | refused |
| `http://localhost:3000` | starts |
| `http://localhost:3000, http://127.0.0.1:3000` | starts, with both origins |

Each refusal is checked for a message that names `CORS_ORIGINS` and does not show the value.

## Accepted risks (version 1)

- **DNS rebinding:** no Host header check is made. Revisit this before hosting.
- **Admin account:** the app has no database-side read-only backstop. Before hosting, it needs a `SELECT`-only user.
