# Tech Stack Decisions: u2-submission-api

**Inputs:**
- `inception/requirements-analysis/requirements.md` (Constraints: Python FastAPI and MySQL; NFR4, NFR5, NFR10);
- team practices (Testing Posture, Deployment and Code Style in `team.md`);
- `inception/units-generation/unit-of-work.md` (U2 notes);
- `construction/u2-submission-api/functional-design/functional-spec.md` and `rules.md`;
- answers in `nfr-requirements-questions.md`: Q1 = A (Python 3.12 or newer), Q2 = A (PyMySQL with one connection per request), Q3 = A (exact versions).

## Decisions

| Area | Decision | Why | Alternatives rejected |
|------|----------|-----|-----------------------|
| Language | Python 3.12 or newer (`requires-python = ">=3.12"`) | Q1 = A; current and supported by every library below | 3.11 (older), 3.13 (not needed) |
| Web framework | FastAPI, served by uvicorn on port 8000, with plain synchronous endpoints | Fixed by the requirements' Constraints. Blocking calls are fine at local scale (NFR6). | Async endpoints with an async driver: more complexity for no gain here |
| Request and response models | Pydantic for the success and error bodies. **Approved exception to the team Code Style rule** ("Pydantic models for request and response bodies"): the request body is read as raw JSON and checked by the unit's own rules (BR1 to BR3), not by a Pydantic request model. Reason: contract C1 fixes the exact messages, their rule order and strict JSON types (D6), which Pydantic's automatic checking and default 422 bodies do not produce. Approved at the NFR Requirements gate (R-06). | Default 422 bodies differ from C5. Strict type rules (D6) need control. | Pydantic request model with custom error mapping: hard to keep the rule order and messages exact |
| MySQL driver | PyMySQL, one connection per request, opened with `connect_timeout=5`, `read_timeout=3`, `write_timeout=3` and `autocommit=True`. Saving is one `INSERT` statement with no separate commit. These timeouts apply to each socket call; the 8-second limit is promised for an unreachable server and a stalled insert (NFR6.3). | Q2 = A; pure Python, with separate connect, read and write timeouts. A connection per request recovers by itself (BR5.4). | mysql-connector-python; SQLAlchemy with a pool (Q2 options B and C) |
| Database | MySQL 8.0.16 or newer, `utf8mb4`, table from `shared/schema.sql` | ADR-008: the rating CHECK needs 8.0.16 | none |
| Settings | Read from `submission-api/.env`, with a committed `.env.example` (NFR1) | Project rules | Settings in code: forbidden |
| CORS | FastAPI's CORS middleware with origins from settings (NFR2). Unexpected errors are caught inside the CORS layer (for example by a middleware or route wrapper added inside it) and turned into the standard 500 answer there, so a 500 also carries CORS headers (NFR2.2). | Contract CORS rules; in Starlette the outermost error handler sits outside the CORS middleware | Relying on an app-wide exception handler alone: its 500 can lack CORS headers |
| Server | uvicorn started with `--host 127.0.0.1 --port 8000` in the documented start command (NFR1.6) | No login and an admin database account: the API must not be reachable from the network | `0.0.0.0`: exposes an unauthenticated writer to the local network |
| Tests | pytest with FastAPI's `TestClient` and pytest-cov (reported, no floor), against the `_test` database | Team Testing Posture | none |
| Formatting and linting | Black and Ruff, configured in `pyproject.toml`, run locally before each pull request | Team Code Style | none |
| Dependency versions | Direct dependencies are listed in `submission-api/requirements.in`. Every package, direct and indirect, is pinned with `==` in `submission-api/requirements.txt`, which is generated from `requirements.in` and committed. Installs always use `pip install -r requirements.txt`. `pyproject.toml` keeps only the Black, Ruff and pytest configuration. Versions change only on purpose in a pull request. | Q3 = A (exact pins), extended at the NFR Requirements gate (R-02) to pin indirect packages too, so every machine installs the same versions | Ranges; direct pins only (indirect packages such as Starlette, anyio and pydantic-core would drift) |

### Direct dependencies (`requirements.in`)

| Package | Why |
|---------|-----|
| `fastapi` | Web framework |
| `uvicorn` | Server |
| `pymysql` | MySQL driver |
| `cryptography` | Lets PyMySQL log in to MySQL 8's default `caching_sha2_password` account without TLS |
| `python-dotenv` | Reads `submission-api/.env` |
| `pytest` | Tests |
| `pytest-cov` | Coverage report (no floor) |
| `httpx` | Needed by FastAPI's `TestClient` |
| `black` | Formatter |
| `ruff` | Linter |

The exact versions are chosen at Code Generation, when `requirements.txt` is first generated.

## Requirements

| ID | Requirement |
|----|-------------|
| NFR4.1 | pytest suite with `TestClient` covering the valid case, every rejection rule (BR2, BR3), every shared example as `shared/examples/README.md` says, the error shape, CORS and the database failure cases. |
| NFR4.2 | Coverage is reported with pytest-cov. No minimum applies, and coverage never fails a run (team practices). |
| NFR4.3 | The suite runs against the separate `_test` database, with the test table recreated each run (BR6.4), and stays green before the pull request merges. |
| NFR5.1 | The README's U2 sections, from a clean checkout: create the databases, fill in `.env`, install with `pip install -r requirements.txt` into a virtual environment, run the create-schema command, start uvicorn with `--host 127.0.0.1 --port 8000`, run the tests. |
| NFR10.1 | Python code passes `black --check` and `ruff check` with the configuration in `submission-api/pyproject.toml`. |
| NFR10.2 | Snake_case naming, type hints on public functions and Pydantic models for answer bodies (team Code Style). The request body is the one approved exception: it is read without a Pydantic model, for the reason in the Request and response models row. |
| NFR4.5 | Every package, direct and indirect, is pinned with `==` in the committed `requirements.txt`, generated from `requirements.in`, so a fresh install on another machine gets the same versions. |
