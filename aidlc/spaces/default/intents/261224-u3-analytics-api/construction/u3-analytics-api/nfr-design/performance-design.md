# Performance Design: u3-analytics-api

**Inputs:**
- `nfr-requirements/performance-requirements.md` (NFR6.1 to NFR6.6 and the Known limit);
- `nfr-requirements/tech-stack-decisions.md`;
- `functional-design/functional-spec.md` (WF1 to WF3);
- `shared/schema.sql`;
- the answer in `nfr-design-questions.md` (Q1 = A).

## One connection, one statement per request (NFR6.3, NFR6.5)

| Endpoint | The single `SELECT` (shape only) | Rows back | Work in Python |
|----------|----------------------------------|-----------|----------------|
| `/products` | `SELECT id, product, product_key, rating, created_at FROM feedback` | one per feedback (≤ 10,000) | Group by `product_key` in a dict. Count, sum the ratings, and keep the row with the latest `(created_at, id)` as the display name (BR1.3). Then sort with the key `(-count, display_name.casefold(), product_key.encode())` (BR1.4). |
| `/overall` | `SELECT COUNT(*), COALESCE(SUM(rating), 0) FROM feedback` | one | Round the average (BR3.1). |
| `/feedback` | `SELECT id, product, rating, comment, created_at FROM feedback ORDER BY <fixed order for the filter> LIMIT 10` | at most 10 | Format each item (BR3.2). |

- **The ORDER BY is fixed text.** The `ORDER BY` clause is picked from three fixed strings, one for each allowed filter (BR2.3):
  - `recent`: `created_at DESC, id DESC`;
  - `high`: `rating DESC, created_at DESC, id DESC`;
  - `low`: `rating ASC, created_at DESC, id DESC`.

  The request's text never becomes part of the SQL (NFR3.1).
- **The products rows are read in one go.** The rows come back with `fetchall()`. At 10,000 short rows this is a few hundred kilobytes, so streaming adds nothing.
- **The SQL never computes an average.** `AVG` and `ROUND` are never used (tech-stack-decisions.md).

## Exact rounding (BR3.1)

The average is the rating total divided by the count, rounded half up to one decimal place, and it is computed with whole numbers only. This snippet is illustrative:

```python
def round_half_up_tenths(total: int, count: int) -> str:
    tenths = (20 * total + count) // (2 * count)   # floor(10*total/count + 0.5)
    return f"{tenths // 10}.{tenths % 10}"
```

Ratings are 1 to 5, so `total` and `count` are positive. The result is exact for any number of rows, and no `Decimal` context or `float` is involved.

- **It replaces the approved wording:** this whole-number formula replaces the `Decimal.quantize(..., ROUND_HALF_UP)` wording in `tech-stack-decisions.md`, which is updated to match. The result is identical: the reviewer compared it with `Decimal` `ROUND_HALF_UP` for every count from 1 to 2000 and found no difference.
- **`SUM` needs `int()`:** MySQL returns `SUM(rating)` as a `DECIMAL`, which PyMySQL gives as `decimal.Decimal`. `storage.read_totals` converts both values with `int()` before returning them, so the formula only ever sees Python `int` values.
- **One argument order:** every function takes `(total, count)`, in that order: `overall_rating(total, count)` and `round_half_up_tenths(total, count)`. `logical-components.md` is updated to match.

Test cases:
- 9 / 4 gives `"2.3"`;
- 47 / 20 gives `"2.4"`;
- 15 / 4 gives `"3.8"` (AC2.1.1);
- 13 / 4 gives `"3.3"` (AC2.2.2);
- 16 / 4 gives `"4.0"` (AC2.2.1);
- 7 / 3 gives `"2.3"`.

## Time budgets (NFR6.1, NFR6.6)

| Path | Budget |
|------|--------|
| Normal call, 10,000 rows | under 1 s in total, made of: connect and login (milliseconds, on `127.0.0.1`), one query, the Python work and closing the connection |
| Unreachable (port refused) | about 2 s on Windows (measured 2.02 s and 2.06 s on the development machine) and close to 0 s on Linux and macOS, then 503 |
| Unreachable (no answer, single address) | 5 s (the connect limit), then 503 |
| Silent server after accept | 3 s (the read limit while waiting for the greeting), then 503 |
| Stalled query | 3 s (the read limit), then 503 |
| Lock wait | 2 s (`lock_wait_timeout`), then 503 (1205) |

Each case stays under the 9 s promise. The case of several stalls in one request is the Known limit in the requirements.

## Timing tests (NFR6.1, NFR6.2, NFR4.6)

- **Own module:** the timing tests live in their own module, `tests/test_timing.py`.
- **Data:** a module-scoped fixture empties the table and fills it once with `executemany`: 10,000 rows over 50 products, all five ratings, and `created_at` values spread over a year with some ties. The table is not emptied between the tests in this module, and the module only reads.
- **Every other module empties the table before each test**, as WF7 step 4 and NFR4.3 say. This is an autouse fixture in `conftest.py`, and `test_timing.py` turns it off. When the timing module finishes, its fixture empties the table, so the next module starts clean.
- **Timing:** there are five separately timed tests:
  - `/products`;
  - `/overall`;
  - `/feedback?filter=recent`;
  - `/feedback?filter=high`;
  - `/feedback?filter=low`.

  Each test calls its endpoint once to warm up, then once timed with `time.perf_counter()` around the `TestClient` call, and asserts the time is `< 1.0` s.

## Slow failure tests (Q1 = A)

- **Slow cases run once each.** The silent greeting, the stalled query and the lock wait each run once, against `GET /api/analytics/overall`.
- **Messages come from the closed-port case.** Each endpoint's own 503 message is checked with the closed-port case.
- **Cost:** the slow and failure tests add about 16 s to a test run on Windows:
  - silent greeting: about 3 s;
  - stalled query: about 3 s;
  - lock wait: about 2 s;
  - closed port on the three endpoints plus the recovery test: about 2 s each.

  Every single case stays under the 9 s limit.

## Not designed in

- No cache, no pool and no async driver (the requirements' "Not required" list).
- No schema change or new index (`shared/` is not edited).
