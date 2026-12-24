"""The Feedback Analytics API: three read-only ``GET /api/analytics/...`` endpoints (C2).

Start it from ``analytics-api/`` with ``uvicorn app.main:app --host 127.0.0.1 --port 8001``.

Layers, outermost first:
1. ``CORSMiddleware``: only the configured origins, GET and OPTIONS, Content-Type, no
   credentials (BR6.2). It is added last, so it wraps every answer, the 500 included.
2. The error-catching middleware: any unexpected exception becomes the standard 500 with the
   endpoint's message (NFR2.2); it also writes one INFO line for each 4xx answer (NFR9.11).
3. The exception handlers in ``errors.py`` (400, 404, 405, 500, 503).
4. Three plain ``def`` routes, which FastAPI runs in its thread pool. Each reads through
   ``storage`` (one connection, one ``SELECT``) and then applies the rules in ``analytics``.

The app reads its settings when this module is imported and refuses to start, naming the
setting, when one is missing or invalid. It does not contact the database at start (BR6.3).
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app import analytics, storage
from app.errors import endpoint_message, error_response, log_server_error, register_error_handlers
from app.models import (
    FeedbackList,
    FeedbackListItem,
    OverallRating,
    ProductRating,
    ProductRatingList,
)
from app.settings import Settings, load_settings, log_level_number

LOGGER_NAME = "analytics_api"
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"

SETTINGS = load_settings()


def configure_logging(settings: Settings) -> logging.Logger:
    """Give the analytics_api logger its own console handler and level (NFR9.14)."""
    logger = logging.getLogger(LOGGER_NAME)
    if not any(getattr(handler, "_analytics_api", False) for handler in logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        handler._analytics_api = True  # type: ignore[attr-defined]
        logger.addHandler(handler)
    logger.setLevel(log_level_number(settings))
    return logger


logger = configure_logging(SETTINGS)


def get_settings() -> Settings:
    """The settings read at start. Tests override this dependency."""
    return SETTINGS


async def catch_unexpected_errors(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Turn any unexpected exception into the standard 500, inside the CORS layer."""
    try:
        response = await call_next(request)
    except Exception as error:  # noqa: BLE001 - every unexpected error is answered 500
        log_server_error(request, 500, type(error).__name__, None)
        return error_response(500, endpoint_message(request))
    if 400 <= response.status_code < 500:
        logger.info("%s %s -> %d", request.method, request.url.path, response.status_code)
    return response


def create_app(settings: Settings) -> FastAPI:
    """Build the app with its middleware, handlers and the three routes."""
    application = FastAPI(
        title="Feedback Analytics API",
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
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["Content-Type"],
        allow_credentials=False,
    )

    @application.get("/api/analytics/products", response_model=ProductRatingList)
    def get_product_ratings(
        current_settings: Settings = Depends(get_settings),
    ) -> ProductRatingList:
        """Product-wise ratings (WF1, US2.1)."""
        rows = storage.read_product_rows(current_settings)
        entries = analytics.product_ratings(rows)
        return ProductRatingList(products=[ProductRating(**entry) for entry in entries])

    @application.get("/api/analytics/overall", response_model=OverallRating)
    def get_overall_rating(current_settings: Settings = Depends(get_settings)) -> OverallRating:
        """The overall rating (WF2, US2.2)."""
        total, count = storage.read_totals(current_settings)
        return OverallRating(
            average_rating=analytics.overall_rating(total, count), total_count=count
        )

    @application.get("/api/analytics/feedback", response_model=FeedbackList)
    def get_feedback_list(
        request: Request, current_settings: Settings = Depends(get_settings)
    ) -> FeedbackList:
        """Up to 10 feedbacks by filter (WF3, US2.3). A bad filter is refused before any read."""
        filter_name = analytics.parse_filter(request.query_params.getlist("filter"))
        rows = storage.read_feedback_list(current_settings, filter_name)
        items = [FeedbackListItem(**item) for item in analytics.feedback_items(rows)]
        return FeedbackList(filter=filter_name, items=items)

    logger.info("CORS origins: %s", ", ".join(settings.cors_origins))
    return application


app = create_app(SETTINGS)
