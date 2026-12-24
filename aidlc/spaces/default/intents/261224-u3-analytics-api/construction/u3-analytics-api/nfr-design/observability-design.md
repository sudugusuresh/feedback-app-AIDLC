# Observability Design: u3-analytics-api

**Inputs:**
- `nfr-requirements/observability-requirements.md` (NFR9.10 to NFR9.14);
- `nfr-requirements/security-requirements.md` (NFR1.4, NFR1.5);
- Unit 2's `submission-api/app/main.py` and `settings.py`, which are read to match their pattern and are not imported.

## Logging

- **Logger:** the app logs through one logger named `analytics_api`. `main.py` sets its level from `settings.log_level`, which is `INFO` when the setting is empty or missing. Logs go to the terminal through Python's standard `logging` handler (NFR9.14).
- **Log lines:**

  | Event | Level | Line (shape) | Requirement |
  |-------|-------|--------------|-------------|
  | 500 or 503 | ERROR | `GET /api/analytics/overall -> 503 OperationalError code=2003` | NFR9.10 |
  | 400, 404, 405 | INFO | `GET /api/analytics/feedback -> 400` | NFR9.11 |
  | Closing a connection failed | DEBUG | `Closing the database connection failed: OperationalError` | NFR9.10 |
  | Start | INFO | `CORS origins: http://localhost:3000` | — |
  | Each request | INFO (uvicorn access log) | `127.0.0.1:52344 - "GET /api/analytics/feedback?filter=high HTTP/1.1" 200` | NFR9.12, NFR1.5 |

  A line never includes exception messages, statement text, connection details or request values beyond the method and the path. The CORS origins are not secret, and Unit 2 logs them the same way.
- **Refused start:** `SettingsError` is raised while the module is imported, so uvicorn prints a traceback. The traceback's last line is `app.settings.SettingsError: Setting <NAME> <what is wrong>.`, and the exit code is not zero. No value appears in it (security-design.md, NFR9.13).

## Health and error signals

- **Up:** any analytics call answers.
- **Database reachable:** `GET /api/analytics/overall` answers 200.
- **Error rate:** the count of ERROR lines in the terminal.

There are no metrics, traces, alerts or SLO dashboards, because the app is a local tool and is not hosted. If it is hosted later, those three signals are where monitoring would start.
