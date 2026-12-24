"""Shared example tests (unit, no database), following the table in shared/examples/README.md.

- ``accept``: the field passes every one of its rules.
- ``reject``: the field fails with exactly the message the README gives for that file.
Examples with no ``field`` apply to every field the README lists for that file.
"""

from __future__ import annotations

import json
from collections.abc import Callable

import pytest

from app.validation import check_comment, check_email, check_product
from tests.conftest import EXAMPLES_DIR

CHECKS: dict[str, Callable[[object], tuple[object, str | None]]] = {
    "product": check_product,
    "email": check_email,
    "comment": check_comment,
}


def _load(file_name: str) -> list[dict[str, str]]:
    return json.loads((EXAMPLES_DIR / file_name).read_text(encoding="utf-8"))


def _cases(file_name: str, default_fields: tuple[str, ...]) -> list:
    cases = []
    for index, example in enumerate(_load(file_name)):
        fields = (example["field"],) if "field" in example else default_fields
        for field in fields:
            cases.append(pytest.param(example, field, id=f"{index}-{field}-{example['expected']}"))
    return cases


def _assert_example(example: dict[str, str], field: str, reject_message: str) -> None:
    value, message = CHECKS[field](example["input"])
    if example["expected"] == "accept":
        assert message is None, f"{example['reason']}: got {message!r}"
        assert value is not None
    else:
        assert message == reject_message, example["reason"]


@pytest.mark.parametrize(("example", "field"), _cases("email-in-text.json", ("product", "comment")))
def test_email_in_text_examples(example: dict[str, str], field: str) -> None:
    _assert_example(example, field, "Please remove the email address from this field.")


LENGTH_MESSAGES = {
    "product": "Product must be 100 characters or fewer.",
    "comment": "Comment must be 1000 characters or fewer.",
    "email": "Email must be 254 characters or fewer.",
}


@pytest.mark.parametrize(("example", "field"), _cases("length.json", ()))
def test_length_examples(example: dict[str, str], field: str) -> None:
    _assert_example(example, field, LENGTH_MESSAGES[field])


REQUIRED_MESSAGES = {
    "product": "Product is required.",
    "comment": "Comment is required.",
    "email": "Email is required.",
}


@pytest.mark.parametrize(("example", "field"), _cases("trimming.json", ("product", "comment")))
def test_trimming_examples(example: dict[str, str], field: str) -> None:
    _assert_example(example, field, REQUIRED_MESSAGES[field])


@pytest.mark.parametrize(("example", "field"), _cases("email-format.json", ("email",)))
def test_email_format_examples(example: dict[str, str], field: str) -> None:
    assert field == "email"
    _assert_example(example, field, "Enter an email address like name@example.com.")


def test_the_agreed_cases_are_present() -> None:
    in_text = {example["input"]: example["expected"] for example in _load("email-in-text.json")}
    assert in_text["josé@exemplo.com"] == "accept"
    assert in_text["mail ravi@example.com."] == "reject"
    assert in_text["ravi@example.com,thanks"] == "reject"
    assert in_text["ravi@example.com1"] == "reject"
    assert any("ſ" in text for text in in_text)
    assert any("K" in text for text in in_text)
    trimming = "".join(example["input"] for example in _load("trimming.json"))
    for character in ("﻿", "\u0085", " ", "　"):
        assert character in trimming
