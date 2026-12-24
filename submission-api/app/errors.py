"""The standard error shape (contract C5) and the handlers that produce it (BR5.5, NFR9.2).

Every 4xx and 5xx answer is exactly ``{"message": ..., "errors": [...]}``. The 500 and 503
handlers write one ERROR log line with the method, path, status, exception class name and
MySQL code, and never the exception's message text or any submitted value (BR5.3, NFR9.4).
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.storage import StorageError, StorageFailureError, StorageUnavailable

logger = logging.getLogger("submission_api")

BODY_NOT_OBJECT = "The request body must be a JSON object."
FIELDS_NEED_FIXING = "Some fields need fixing."
NOT_SAVED = "Feedback could not be saved, try again later."
NOT_FOUND = "The requested path does not exist."
METHOD_NOT_ALLOWED = "This method is not allowed on this path."
BAD_REQUEST = "The request could not be processed."


class FieldError(BaseModel):
    """One invalid field and the message shown under it."""

    model_config = ConfigDict(extra="forbid")

    field: Literal["product", "email", "comment", "rating"]
    message: str


class ErrorResponse(BaseModel):
    """The body of every 4xx and 5xx answer."""

    model_config = ConfigDict(extra="forbid")

    message: str
    errors: list[FieldError]


class InvalidSubmissionError(Exception):
    """Raised by the route for a 422: a body that is not one JSON object, or field errors."""

    def __init__(self, message: str, errors: Sequence[tuple[str, str]] = ()) -> None:
        super().__init__(message)
        self.message = message
        self.errors = [FieldError(field=field, message=text) for field, text in errors]


def error_response(
    status_code: int,
    message: str,
    errors: Sequence[FieldError] = (),
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build a JSON answer in the standard error shape."""
    body = ErrorResponse(message=message, errors=list(errors))
    return JSONResponse(status_code=status_code, content=body.model_dump(), headers=headers)


def log_server_error(
    request: Request, status_code: int, error_class: str, code: int | None
) -> None:
    """Write the one ERROR line for a 500 or 503 (no message text, no submitted values)."""
    logger.error(
        "%s %s %d %s code=%s",
        request.method,
        request.url.path,
        status_code,
        error_class,
        code if code is not None else "none",
    )


async def handle_http_exception(request: Request, exc: Exception) -> JSONResponse:
    """404, 405 and any other framework HTTP error, in the standard shape."""
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == 404:
        message = NOT_FOUND
    elif exc.status_code == 405:
        message = METHOD_NOT_ALLOWED
    elif exc.status_code >= 500:
        message = NOT_SAVED
    else:
        message = BAD_REQUEST
    return error_response(exc.status_code, message, headers=getattr(exc, "headers", None))


async def handle_request_validation_error(request: Request, exc: Exception) -> JSONResponse:
    """Replace FastAPI's default 422 body with the standard shape."""
    return error_response(422, BODY_NOT_OBJECT)


async def handle_invalid_submission(request: Request, exc: Exception) -> JSONResponse:
    """422 for a refused body or for field errors."""
    assert isinstance(exc, InvalidSubmissionError)
    return error_response(422, exc.message, exc.errors)


async def handle_storage_failure(request: Request, exc: Exception) -> JSONResponse:
    """503 for StorageUnavailable, 500 for StorageError; one ERROR log line each."""
    assert isinstance(exc, StorageFailureError)
    status_code = 503 if isinstance(exc, StorageUnavailable) else 500
    log_server_error(request, status_code, exc.error_class, exc.code)
    return error_response(status_code, NOT_SAVED)


def register_error_handlers(app: FastAPI) -> None:
    """Attach every handler to ``app``."""
    app.add_exception_handler(StarletteHTTPException, handle_http_exception)
    app.add_exception_handler(RequestValidationError, handle_request_validation_error)
    app.add_exception_handler(InvalidSubmissionError, handle_invalid_submission)
    app.add_exception_handler(StorageUnavailable, handle_storage_failure)
    app.add_exception_handler(StorageError, handle_storage_failure)
