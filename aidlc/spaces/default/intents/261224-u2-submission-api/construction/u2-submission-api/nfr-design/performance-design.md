# Performance Design: u2-submission-api

**Inputs:** `nfr-requirements/performance-requirements.md` (NFR6.1 to NFR6.3), `tech-stack-decisions.md`; `functional-design/functional-spec.md` (W1); `inception/contract-design/contract-summary.md` (the 5-second connect limit, the UI's 10-second timeout).

## Time budget for one submission

| Step | Limit | Set by |
|------|-------|--------|
| CORS, reading the body, validation | No database work; well under 100 ms (NFR6.2) | Pure Python in `validation.py` |
| Open the connection, including login and the session limits | 5 s to open the socket; 3 s for each later socket call | `connect_timeout=5`, `read_timeout=3`, `write_timeout=3`, `init_command` (reliability-design.md) |
| Read the UTC time | none | `clock.utc_now()` |
| One `INSERT`, saved at once | 2 s waiting for locks on the server, 3 s for each socket call on the client | the session lock limits, `read_timeout=3`, `autocommit=True` (no separate commit) |

**Ceiling.** The 8-second promise (NFR6.3, below the UI's 10 s) covers the two cases the requirements name, and both are tested:
- an unreachable server, which stops at 5 s;
- a stalled insert, which stops at 2 s on the server after a fast connect.

**Known limit (R-04).** The timeouts apply to each socket call, not to the whole request. If several steps stall one after another, the total can pass 10 seconds: a slow connect (up to 5 s), then a slow login or session setup (up to 3 s), then a slow insert (up to 3 s). The UI then shows its own timeout message (contract D4). This needs a server that is up but answering very slowly, which is unlikely on a local machine. It is accepted rather than adding a total deadline.

## Choices

- **Validation before connecting.** A refused request never opens a connection, so 404, 405 and 422 stay fast and keep working while MySQL is down (NFR6.2).
- **Body read in an async dependency, route kept synchronous (R-01).** Starlette reads a request body only with `await`. A small `async` dependency reads the raw bytes; the route itself is a plain `def` that receives them. FastAPI therefore runs the route, and all its database work, in its thread pool, so a stalled insert never blocks the event loop or other requests (NFR6.5).

  ```python
  async def raw_body(request: Request) -> bytes:
      return await request.body()

  @app.post("/api/feedback", status_code=201)
  def submit(request: Request, body: bytes = Depends(raw_body),
             settings: Settings = Depends(get_settings),
             clock: Clock = Depends(get_clock)) -> SubmitSuccess:
      ...  # content type, json.loads, validate, storage.save(...)
  ```

- **No pool.** Opening one local connection takes milliseconds, well inside NFR6.1's 1 second, and a fresh connection per request recovers by itself (NFR9.3).
- **No cache.** The unit only writes, so there is nothing to cache.
- **Index use.** The insert touches only the primary key and the `product_key` index (contract C3). At 10,000 rows it stays in the low milliseconds (NFR6.1).

## Checks

| Requirement | Test |
|-------------|------|
| NFR6.1 | Seed 10,000 rows, time one POST, and assert it takes under 1 s. |
| NFR6.2 | With the port set to a closed local port, 404, 405 and 422 still answer, each in under 100 ms. |
| NFR6.3 | With a closed local port, the answer is 503 within 8 s. With a second connection holding `LOCK TABLES feedback WRITE`, the answer is 503 within 8 s. |
| R-01 | While one POST is stalled on the table lock (in a background thread), a second request (a 422) is answered within 1 s. |
