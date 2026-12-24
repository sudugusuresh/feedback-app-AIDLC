"""The submission rules BR1.2 to BR4.1, as pure functions (no FastAPI, no database).

- ``parse_json_object`` reads the raw body: it must be one JSON object (BR1.2); a repeated
  key keeps its last value (BR1.4).
- ``validate`` keeps only product, email, comment and rating (BR1.3), trims the text fields
  (BR2.1), checks every field in the contract's rule order and reports each failing field
  once, with the message of the first rule it fails (BR2.2 to BR3.8).
- ``build_product_key`` builds the grouping key (BR4.1).

"English letters" are exactly A to Z and a to z. The patterns below use explicit ranges and
no IGNORECASE flag, because Python's case-insensitive matching would let the long s (U+017F)
and the Kelvin sign (U+212A) match ``s`` and ``k``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, NamedTuple

# Unicode White_Space (Unicode 15) plus U+FEFF: the one trimming set (contract C1/C4).
TRIM_CHARACTERS = (
    "\u0009\u000a\u000b\u000c\u000d"  # tab, line feed, vertical tab, form feed, carriage return
    " \u0085  "
    "           "
    "    　"
    "﻿"
)
_WHITESPACE_RUN = re.compile("[" + re.escape(TRIM_CHARACTERS) + "]+")

_LOCAL_PART = r"[A-Za-z0-9._%+\-]+"
_DOMAIN = r"[A-Za-z0-9.\-]*\.[A-Za-z]{2,}"
_EMAIL_PATTERN = re.compile(_LOCAL_PART + "@" + _DOMAIN)

PRODUCT_MAX = 100
EMAIL_MAX = 254
COMMENT_MAX = 1000

PRODUCT_REQUIRED = "Product is required."
PRODUCT_TOO_LONG = "Product must be 100 characters or fewer."
EMAIL_REQUIRED = "Email is required."
EMAIL_FORMAT = "Enter an email address like name@example.com."
EMAIL_TOO_LONG = "Email must be 254 characters or fewer."
COMMENT_REQUIRED = "Comment is required."
COMMENT_TOO_LONG = "Comment must be 1000 characters or fewer."
REMOVE_EMAIL = "Please remove the email address from this field."
RATING_INVALID = "Choose a rating from 1 to 5."


class BodyNotObjectError(ValueError):
    """The body is empty, not JSON, or JSON that is not an object (BR1.2)."""


class FieldIssue(NamedTuple):
    """One invalid field and its C1 message."""

    field: str
    message: str


@dataclass(frozen=True)
class FeedbackSubmission:
    """A submission that passed every rule: trimmed text, an integer rating, its key."""

    product: str
    product_key: str
    email: str
    comment: str
    rating: int


def trim(text: str) -> str:
    """Remove the trimming set from both ends only (BR2.1)."""
    return text.strip(TRIM_CHARACTERS)


def contains_email(text: str) -> bool:
    """True when any part of ``text`` is an email address (BR3.7)."""
    return _EMAIL_PATTERN.search(text) is not None


def is_email_shape(text: str) -> bool:
    """True when the whole of ``text`` is an email address (BR3.3)."""
    return _EMAIL_PATTERN.fullmatch(text) is not None


def build_product_key(product: str) -> str:
    """Trim, collapse every whitespace run to one space, lower-case; no normalization."""
    return _WHITESPACE_RUN.sub(" ", trim(product)).lower()


class OutOfRangeNumber:
    """A JSON integer with too many digits to be a rating (it is far outside 1 to 5).

    Python refuses to convert integers longer than its digit limit, so such a number is kept
    as this marker instead. It is not an ``int``, so every field check refuses it with the
    field's normal message, exactly like any other out-of-range number (BR2.3).
    """

    __slots__ = ("digits",)

    def __init__(self, digits: str) -> None:
        self.digits = digits

    def __repr__(self) -> str:
        return f"OutOfRangeNumber({len(self.digits)} characters)"


# Longer integers are never 1 to 5, and stay well under Python's int digit limit.
_MAX_INT_DIGITS = 100
_UTF8_BOM = b"\xef\xbb\xbf"
_LONE_SURROGATE = re.compile("[\ud800-\udfff]")


def _parse_int(text: str) -> int | OutOfRangeNumber:
    if len(text) > _MAX_INT_DIGITS:
        return OutOfRangeNumber(text)
    return int(text)


def _refuse_constant(name: str) -> Any:
    """NaN, Infinity and -Infinity are not JSON (RFC 8259); refuse them like invalid JSON."""
    raise ValueError(f"{name} is not JSON")


def _has_lone_surrogate(value: Any) -> bool:
    """True when any key or text anywhere in ``value`` holds a lone surrogate (no recursion)."""
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            if _LONE_SURROGATE.search(item):
                return True
        elif isinstance(item, dict):
            pending.extend(item.keys())
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return False


def parse_json_object(raw: bytes) -> dict[str, Any]:
    """Parse the body as one JSON object; a repeated key keeps its last value.

    The body is unreadable, and refused like invalid JSON (BR1.2), when it is not valid
    UTF-8 (UTF-16 and UTF-32 included), holds NaN, Infinity or -Infinity, or holds text with
    a lone surrogate such as ``"\\ud800"``, which can never be stored as UTF-8. One UTF-8
    byte-order mark at the very start is skipped, as before.
    """
    if not raw:
        raise BodyNotObjectError("empty body")
    if raw.startswith(_UTF8_BOM):
        raw = raw[len(_UTF8_BOM) :]
    try:
        text = raw.decode("utf-8")
        value = json.loads(text, parse_int=_parse_int, parse_constant=_refuse_constant)
    except (ValueError, RecursionError):
        raise BodyNotObjectError("not JSON") from None
    if not isinstance(value, dict):
        raise BodyNotObjectError("not an object")
    if _has_lone_surrogate(value):
        raise BodyNotObjectError("not JSON")
    return value


def _text_value(value: object) -> str | None:
    """The trimmed text, or None when the value is missing, not text, or blank (BR2.2)."""
    if not isinstance(value, str):
        return None
    trimmed = trim(value)
    return trimmed or None


def check_product(value: object) -> tuple[str | None, str | None]:
    """Return (trimmed product, None) or (None, message)."""
    text = _text_value(value)
    if text is None:
        return None, PRODUCT_REQUIRED
    if len(text) > PRODUCT_MAX:
        return None, PRODUCT_TOO_LONG
    if contains_email(text):
        return None, REMOVE_EMAIL
    return text, None


def check_email(value: object) -> tuple[str | None, str | None]:
    """Return (trimmed email, None) or (None, message)."""
    text = _text_value(value)
    if text is None:
        return None, EMAIL_REQUIRED
    if not is_email_shape(text):
        return None, EMAIL_FORMAT
    if len(text) > EMAIL_MAX:
        return None, EMAIL_TOO_LONG
    return text, None


def check_comment(value: object) -> tuple[str | None, str | None]:
    """Return (trimmed comment, None) or (None, message)."""
    text = _text_value(value)
    if text is None:
        return None, COMMENT_REQUIRED
    if len(text) > COMMENT_MAX:
        return None, COMMENT_TOO_LONG
    if contains_email(text):
        return None, REMOVE_EMAIL
    return text, None


def check_rating(value: object) -> tuple[int | None, str | None]:
    """Only the JSON integers 1 to 5 pass; bool, float, text and null fail (BR2.3)."""
    if type(value) is int and 1 <= value <= 5:
        return value, None
    return None, RATING_INVALID


def validate(data: dict[str, Any]) -> tuple[FeedbackSubmission | None, list[FieldIssue]]:
    """Check the four fields. Returns (submission, []) or (None, issues in field order)."""
    product, product_issue = check_product(data.get("product"))
    email, email_issue = check_email(data.get("email"))
    comment, comment_issue = check_comment(data.get("comment"))
    rating, rating_issue = check_rating(data.get("rating"))

    issues = [
        FieldIssue(field, message)
        for field, message in (
            ("product", product_issue),
            ("email", email_issue),
            ("comment", comment_issue),
            ("rating", rating_issue),
        )
        if message is not None
    ]
    if issues:
        return None, issues
    assert product is not None and email is not None and comment is not None
    assert rating is not None
    return (
        FeedbackSubmission(
            product=product,
            product_key=build_product_key(product),
            email=email,
            comment=comment,
            rating=rating,
        ),
        [],
    )
