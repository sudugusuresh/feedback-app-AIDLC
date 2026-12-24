"""The Feedback Submission API: ``POST /api/feedback`` (contract C1, W1).

Start it from ``submission-api/`` with ``uvicorn app.main:app --host 127.0.0.1 --port 8000``.

Layers, outermost first:
1. ``CORSMiddleware``: only the configured origins, POST and OPTIONS, Content-Type, no
   credentials (BR6.3). It is added last, so it wraps every answer, the 500 included.
2. The error-catching middleware: any unexpected exception becomes the standard 500
   (NFR2.2); it also writes one INFO line for each 4xx answer (NFR1.5).
3. The exception handlers in ``errors.py`` (404, 405, 422, 500, 503).
4. The ``raw_body`` async dependency, then the plain ``def`` route, which FastAPI runs in its
   thread pool, so a stalled insert never blocks other requests (performance-design.md R-01).

The app reads its settings at start and stops with an error naming any missing setting. It
does not contact the database until a valid submission arrives.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import storage
from app.clock import Clock, utc_now
from app.errors import (
    BODY_NOT_OBJECT,
    FIELDS_NEED_FIXING,
    NOT_SAVED,
    InvalidSubmissionError,
    error_response,
    log_server_error,
    register_error_handlers,
)
from app.settings import Settings, load_settings, log_level_number
from app.validation import BodyNotObjectError, parse_json_object, validate

LOGGER_NAME = "submission_api"
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"

SETTINGS = load_settings()


def configure_logging(settings: Settings) -> logging.Logger:
    """Give the submission_api logger its own console handler and level (NFR9.7)."""
    logger = logging.getLogger(LOGGER_NAME)
    if not any(getattr(handler, "_submission_api", False) for handler in logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        handler._submission_api = True  # type: ignore[attr-defined]
        logger.addHandler(handler)
    logger.setLevel(log_level_number(settings))
    return logger


logger = configure_logging(SETTINGS)


class SubmitSuccess(BaseModel):
    """The 201 answer body."""

    message: str


def get_settings() -> Settings:
    """The settings read at start. Tests override this dependency."""
    return SETTINGS


def get_clock() -> Clock:
    """The UTC clock. Tests override this dependency with a fixed time."""
    return utc_now


def is_json_content_type(content_type: str | None) -> bool:
    """True for ``application/json``, with any parameters, matched ignoring case (BR1.1)."""
    if not content_type:
        return False
    return content_type.split(";", 1)[0].strip().lower() == "application/json"


async def raw_body(request: Request) -> bytes | None:
    """Read the raw body, or None when the request is not declared as JSON (not read)."""
    if not is_json_content_type(request.headers.get("content-type")):
        return None
    return await request.body()


async def catch_unexpected_errors(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Turn any unexpected exception into the standard 500, inside the CORS layer."""
    try:
        response = await call_next(request)
    except Exception as error:  # noqa: BLE001 - every unexpected error is answered 500
        log_server_error(request, 500, type(error).__name__, None)
        return error_response(500, NOT_SAVED)
    if 400 <= response.status_code < 500:
        logger.info("%s %s %d", request.method, request.url.path, response.status_code)
    return response


def create_app(settings: Settings) -> FastAPI:
    """Build the app with its middleware, handlers and the one route."""
    application = FastAPI(
        title="Feedback Submission API",
        redirect_slashes=False,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    register_error_handlers(application)
    application.middleware("http")(catch_unexpected_errors)  # added first: inner
    application.add_middleware(  # added last: outermost
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["POST", "OPTIONS"],
        allow_headers=["Content-Type"],
        allow_credentials=False,
    )

    @application.post("/api/feedback", status_code=201, response_model=SubmitSuccess)
    def submit_feedback(
        body: bytes | None = Depends(raw_body),
        current_settings: Settings = Depends(get_settings),
        clock: Clock = Depends(get_clock),
    ) -> SubmitSuccess:
        """Check one feedback and save it (W1 steps 3 to 14)."""
        if body is None:
            raise InvalidSubmissionError(BODY_NOT_OBJECT)
        try:
            data = parse_json_object(body)
        except BodyNotObjectError:
            raise InvalidSubmissionError(BODY_NOT_OBJECT) from None
        submission, issues = validate(data)
        if submission is None:
            raise InvalidSubmissionError(FIELDS_NEED_FIXING, issues)
        storage.save(submission, current_settings, clock)
        return SubmitSuccess(message="Feedback submitted")

    logger.info("CORS origins allowed: %s", ", ".join(settings.cors_origins))
    return application


app = create_app(SETTINGS)
