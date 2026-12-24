# Security Design: u2-submission-api

**Inputs:**
- `nfr-requirements/security-requirements.md` (NFR1.1 to NFR1.6, NFR2.1 to NFR2.3, NFR3.1 to NFR3.3, NFR4.4);
- `nfr-requirements/tech-stack-decisions.md` (Server and CORS rows);
- `functional-design/functional-spec.md` and `rules.md` (BR1.1, BR4.4, BR5.3, BR6.2 to BR6.4);
- `inception/contract-design/contract-summary.md` (CORS rules, C5);
- the project rules in `project.md`.

## Threats and controls

| Threat | Control | Where |
|--------|---------|-------|
| Connection secrets leak into git | Settings only from `submission-api/.env` or the environment. `.gitignore` excludes `.env` before it is created. `.env.example` holds placeholder values only. | `settings.py`, `.gitignore`, `.env.example` (NFR1.1, NFR1.2) |
| App starts with a half-filled configuration | `Settings` is built once at start-up; any missing or empty required setting raises an error naming the setting, never its value. | `settings.py` (NFR1.3) |
| Another device on the network writes feedback | uvicorn runs with `--host 127.0.0.1 --port 8000` in the README start command; `0.0.0.0` is never documented. | README (NFR1.6) |
| Another website posts through the person's browser | `CORSMiddleware` with `allow_origins` = the exact configured list, `allow_methods=["POST", "OPTIONS"]`, `allow_headers=["Content-Type"]`, `allow_credentials=False`. Only `application/json` bodies are read, so a `text/plain` "simple request" cannot submit. | `main.py`, route (NFR2.1, NFR2.3) |
| Error answers lack CORS headers, hiding errors from the UI | An error-catching middleware is added before `CORSMiddleware`, so CORS wraps it: every 500 is built inside the CORS layer. | `main.py` (NFR2.2) |
| SQL injection through free text | One fixed `INSERT` with `%s` placeholders; PyMySQL binds the values. No statement is built from request data. | `storage.py` (NFR3.1) |
| Markup in feedback text | Stored exactly as sent after trimming; the API neither escapes nor strips it, and the UI shows it as plain text. | `storage.py` (NFR3.3) |
| Internal details in answers | Every error answer is built from `errors.py`'s fixed messages; exception text never reaches a body. | `errors.py` (NFR3.2) |
| Personal data or secrets in logs | Error log lines hold the path, the exception class name and the MySQL error code only (never the message text, which can quote submitted values). Request bodies are never logged. | `main.py`, `storage.py` (NFR1.4, NFR1.5) |
| Tests wipe the development database | `conftest.py` checks that the test database name ends in `_test` and differs from the main name before any drop or create, and stops the run otherwise. | `tests/conftest.py` (NFR4.4) |

## Sketch: middleware order

```python
app = FastAPI()
app.middleware("http")(catch_unexpected_errors)   # added first: inner
app.add_middleware(CORSMiddleware,                # added last: outermost
    allow_origins=settings.cors_origins,
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["Content-Type"],
    allow_credentials=False)
```

In Starlette the last middleware added is the outermost, so CORS headers are added to every answer the inner layers produce, the 500 included.

## Settings

| Setting | Meaning | Required |
|---------|---------|----------|
| `MYSQL_HOST` | Database host | yes |
| `MYSQL_PORT` | Database port | yes |
| `MYSQL_USER` | Database user | yes |
| `MYSQL_PASSWORD` | Database password | yes |
| `MYSQL_DATABASE` | Main database name | yes |
| `MYSQL_TEST_DATABASE` | Test database name; must end in `_test` | for tests |
| `CORS_ORIGINS` | Comma-separated exact origins, for example `http://localhost:3000` (contract CORS rules). The app refuses to start, with an error naming the setting, if it is empty or contains `*` (NFR2.1, R-07). | yes |
| `LOG_LEVEL` | Log level | no, default `INFO` |

`.env.example` lists these names with placeholder values only. The real values are asked of the person at Code Generation (project rule).

## Accepted risk: DNS rebinding (R-08)

A malicious website could point its own host name at 127.0.0.1 and post to the API from the person's browser. Its requests are then same-origin to the browser, so CORS does not stop them. Version 1 adds no `Host` header check: the person accepted this risk for a local, single-user tool. **Revisit before hosting:** add a trusted-host check (for example Starlette's `TrustedHostMiddleware` with `127.0.0.1` and `localhost`) together with the limited MySQL user.

## Out of scope

No authentication, authorization, rate limiting, TLS or encryption at rest: local single-user tool (requirements A5, Out of Scope). The README says the admin account is for local use only, and that a limited MySQL user is needed before any hosting.
