"""The success bodies of contract C2, with exactly the contract's fields (closed shapes).

``extra="forbid"`` means no other field, an email above all, can ever be added to an answer
(BR4.1, NFR3.5).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class ProductRating(BaseModel):
    """One entry of the product-wise ratings (FR3.1)."""

    model_config = ConfigDict(extra="forbid")

    product_key: str
    display_name: str
    feedback_count: int
    average_rating: str


class ProductRatingList(BaseModel):
    """The answer of ``GET /api/analytics/products``."""

    model_config = ConfigDict(extra="forbid")

    products: list[ProductRating]


class OverallRating(BaseModel):
    """The answer of ``GET /api/analytics/overall``; ``average_rating`` is null when empty."""

    model_config = ConfigDict(extra="forbid")

    average_rating: str | None
    total_count: int


class FeedbackListItem(BaseModel):
    """One feedback of the filtered list, without its email (FR3.3, FR3.4)."""

    model_config = ConfigDict(extra="forbid")

    id: int
    product: str
    rating: int
    comment: str
    created_at: str


class FeedbackList(BaseModel):
    """The answer of ``GET /api/analytics/feedback``: the filter applied and up to 10 items."""

    model_config = ConfigDict(extra="forbid")

    filter: Literal["recent", "high", "low"]
    items: list[FeedbackListItem]
