"""The standard error shape (contract C5) and the handlers that produce it (BR5.2 to BR5.6).

Every 4xx and 5xx answer is exactly ``{"message": ..., "errors": []}``. The 500 and 503
answers use the endpoint's own message. A 500 or 503 writes one ERROR line with the method,
the path, the status, the exception class name and the MySQL code; it never writes the
exception's message text, a statement, a connection detail or a request value (NFR9.10,
NFR1.4). The INFO line for each 4xx answer is written by the error-catching middleware in
``main.py`` (NFR9.11).
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.analytics import UNKNOWN_FILTER_MESSAGE, UnknownFilterError
from app.storage import StorageFailureError, StorageUnavailable

logger = logging.getLogger("analytics_api")

PRODUCTS_FAILED = "Could not load the product ratings."
OVERALL_FAILED = "Could not load the overall rating."
FEEDBACK_FAILED = "Could not load the feedback list."
NOT_FOUND = "The requested path does not exist."
METHOD_NOT_ALLOWED = "This method is not allowed on this path."
BAD_REQUEST = "The request could not be processed."
SERVER_FAILED = "The request could not be completed."

ENDPOINT_MESSAGES = {
    "/api/analytics/products": PRODUCTS_FAILED,
    "/api/analytics/overall": OVERALL_FAILED,
    "/api/analytics/feedback": FEEDBACK_FAILED,
}


class ErrorResponse(BaseModel):
    """The body of every 4xx and 5xx answer; ``errors`` is always empty for this unit."""

    model_config = ConfigDict(extra="forbid")

    message: str
    errors: list[Any] = Field(default_factory=list, max_length=0)


def error_response(
    status_code: int, message: str, headers: dict[str, str] | None = None
) -> JSONResponse:
    """Build a JSON answer in the standard error shape."""
    body = ErrorResponse(message=message, errors=[])
    return JSONResponse(status_code=status_code, content=body.model_dump(), headers=headers)


def endpoint_message(request: Request) -> str:
    """The 500/503 message of the endpoint that ``request`` called."""
    return ENDPOINT_MESSAGES.get(request.url.path, SERVER_FAILED)


def log_server_error(
    request: Request, status_code: int, error_class: str, code: int | None
) -> None:
    """Write the one ERROR line for a 500 or 503 (no message text, no values)."""
    logger.error(
        "%s %s -> %d %s code=%s",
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
        message = endpoint_message(request)
    else:
        message = BAD_REQUEST
    return error_response(exc.status_code, message, headers=getattr(exc, "headers", None))


async def handle_request_validation_error(request: Request, exc: Exception) -> JSONResponse:
    """Replace FastAPI's default 422 body with the standard shape (no route takes a body)."""
    return error_response(400, BAD_REQUEST)


async def handle_unknown_filter(request: Request, exc: Exception) -> JSONResponse:
    """400 for a filter other than recent, high or low (BR2.2)."""
    return error_response(400, UNKNOWN_FILTER_MESSAGE)


async def handle_storage_failure(request: Request, exc: Exception) -> JSONResponse:
    """503 for StorageUnavailable, 500 for StorageError; one ERROR log line each."""
    assert isinstance(exc, StorageFailureError)
    status_code = 503 if isinstance(exc, StorageUnavailable) else 500
    log_server_error(request, status_code, exc.error_class, exc.code)
    return error_response(status_code, endpoint_message(request))


def register_error_handlers(app: FastAPI) -> None:
    """Attach every handler to ``app``."""
    app.add_exception_handler(StarletteHTTPException, handle_http_exception)
    app.add_exception_handler(RequestValidationError, handle_request_validation_error)
    app.add_exception_handler(UnknownFilterError, handle_unknown_filter)
    app.add_exception_handler(StorageFailureError, handle_storage_failure)
