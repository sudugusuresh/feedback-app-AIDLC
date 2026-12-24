"""Validation tests (unit, no database): BR1.2 to BR4.1 and the C1 field messages."""

from __future__ import annotations

import pytest

from app.validation import (
    BodyNotObjectError,
    FieldIssue,
    OutOfRangeNumber,
    build_product_key,
    check_rating,
    parse_json_object,
    validate,
)

VALID = {
    "product": "Phone X",
    "email": "ravi@example.com",
    "comment": "Great battery",
    "rating": 5,
}


def _issues(**changes: object) -> list[FieldIssue]:
    data = dict(VALID)
    for key, value in changes.items():
        if value is _MISSING:
            data.pop(key)
        else:
            data[key] = value
    submission, issues = validate(data)
    assert (submission is None) == bool(issues)
    return issues


_MISSING = object()


def test_a_valid_body_gives_a_trimmed_submission_with_its_key() -> None:
    submission, issues = validate(
        dict(VALID, product="  Phone   X  ", comment="　Great battery\n", rating=4)
    )
    assert issues == []
    assert submission is not None
    assert submission.product == "Phone   X"
    assert submission.product_key == "phone x"
    assert submission.email == "ravi@example.com"
    assert submission.comment == "Great battery"
    assert submission.rating == 4


def test_unknown_fields_are_ignored() -> None:
    submission, issues = validate(dict(VALID, id=99, created_at="2020-01-01", foo=[1]))
    assert issues == [] and submission is not None


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("product", "Product is required."),
        ("email", "Email is required."),
        ("comment", "Comment is required."),
        ("rating", "Choose a rating from 1 to 5."),
    ],
)
@pytest.mark.parametrize("bad_value", [_MISSING, None, "", "    ", 123, ["x"], {"a": 1}, True])
def test_each_field_missing_blank_or_wrongly_typed(field: str, message: str, bad_value) -> None:
    assert _issues(**{field: bad_value}) == [FieldIssue(field, message)]


@pytest.mark.parametrize("rating", [0, 6, -1, 3.5, 3.0, 4e0, "3", True, False, None, [3]])
def test_rating_must_be_a_json_integer_from_1_to_5(rating: object) -> None:
    assert _issues(rating=rating) == [FieldIssue("rating", "Choose a rating from 1 to 5.")]


@pytest.mark.parametrize("rating", [1, 2, 3, 4, 5])
def test_ratings_1_to_5_pass(rating: int) -> None:
    assert _issues(rating=rating) == []


def test_ratings_parsed_from_json_text_keep_their_json_type() -> None:
    assert validate(parse_json_object(b'{"rating": 3.0}'))[1][-1].field == "rating"
    assert validate(parse_json_object(b'{"rating": true}'))[1][-1].field == "rating"
    body = b'{"product":"P","email":"a@b.co","comment":"c","rating":3}'
    assert validate(parse_json_object(body))[1] == []


def test_several_invalid_fields_are_each_reported_once_in_field_order() -> None:
    issues = _issues(
        product="ravi@site123.com",
        email="o'brien@example.com",
        comment="x" * 1001,
        rating=True,
    )
    assert issues == [
        FieldIssue("product", "Please remove the email address from this field."),
        FieldIssue("email", "Enter an email address like name@example.com."),
        FieldIssue("comment", "Comment must be 1000 characters or fewer."),
        FieldIssue("rating", "Choose a rating from 1 to 5."),
    ]


def test_first_failing_rule_wins_for_each_field() -> None:
    # Over-long product that also holds an email: the length message comes first.
    assert _issues(product="ravi@example.com " + "x" * 100) == [
        FieldIssue("product", "Product must be 100 characters or fewer.")
    ]
    # Badly shaped and over-long email: the format message comes first.
    assert _issues(email="a b" + "x" * 300) == [
        FieldIssue("email", "Enter an email address like name@example.com.")
    ]


def test_an_empty_object_reports_all_four_fields() -> None:
    assert [issue.field for issue in validate({})[1]] == ["product", "email", "comment", "rating"]


def test_product_key_collapses_whitespace_and_lower_cases_without_normalization() -> None:
    assert build_product_key("  Phone   X  ") == "phone x"
    assert build_product_key("Phone\t 　X") == "phone x"
    assert build_product_key("CAFÉ") == "café"
    composed = "café"
    decomposed = "café"
    assert build_product_key(composed) != build_product_key(decomposed)
    assert build_product_key(decomposed) == decomposed


@pytest.mark.parametrize(
    "raw", [b"", b"   ", b"not json", b"[1, 2]", b'"text"', b"42", b"true", b"null", b"{", b"\xff"]
)
def test_a_body_that_is_not_one_json_object_is_refused(raw: bytes) -> None:
    with pytest.raises(BodyNotObjectError):
        parse_json_object(raw)


def test_a_repeated_key_keeps_its_last_value() -> None:
    assert parse_json_object(b'{"rating": 1, "rating": 4}') == {"rating": 4}


VALID_JSON = '{"product":"P","email":"a@b.co","comment":"c","rating":3}'


@pytest.mark.parametrize(
    "raw",
    [
        b'{"product":"c\\ud800","email":"a@b.co","comment":"c","rating":3}',
        b'{"product":"P","email":"a\\udfff@b.co","comment":"c","rating":3}',
        b'{"product":"P","email":"a@b.co","comment":"x\\udc00y","rating":3}',
        b'{"product":"P","email":"a@b.co","comment":"c","rating":3,"extra":"\\ud83d"}',
        b'{"product":"P","email":"a@b.co","comment":"c","rating":3,"\\ud800":1}',
        b'{"product":"P","email":"a@b.co","comment":"c","rating":3,"n":[{"d":["\\ude00"]}]}',
        b'{"product":"P","email":"a@b.co","comment":"\\ude00\\ud83d","rating":3}',
    ],
    ids=["product", "email", "comment", "other-field", "key", "nested", "reversed-pair"],
)
def test_text_with_a_lone_surrogate_is_refused_like_invalid_json(raw: bytes) -> None:
    with pytest.raises(BodyNotObjectError):
        parse_json_object(raw)


def test_a_surrogate_pair_is_one_character_and_is_accepted() -> None:
    data = parse_json_object(
        b'{"product":"P","email":"a@b.co","comment":"smile \\ud83d\\ude00","rating":3}'
    )
    assert data["comment"] == "smile \U0001f600"
    assert validate(data)[1] == []


@pytest.mark.parametrize(
    "raw",
    [
        b'{"rating": NaN}',
        b'{"rating": Infinity}',
        b'{"rating": -Infinity}',
        b'{"product":"P","email":"a@b.co","comment":"c","rating":3,"x":[NaN]}',
    ],
    ids=["nan", "infinity", "minus-infinity", "nested-nan"],
)
def test_nan_and_infinity_are_refused_like_invalid_json(raw: bytes) -> None:
    with pytest.raises(BodyNotObjectError):
        parse_json_object(raw)


@pytest.mark.parametrize(
    "raw",
    [
        VALID_JSON.encode("utf-16"),
        VALID_JSON.encode("utf-16-le"),
        VALID_JSON.encode("utf-16-be"),
        VALID_JSON.encode("utf-32"),
        VALID_JSON.replace('"P"', '"caf\xe9"').encode("latin-1"),
        b'{"product":"\xed\xa0\x80","email":"a@b.co","comment":"c","rating":3}',
    ],
    ids=["utf-16-bom", "utf-16-le", "utf-16-be", "utf-32", "latin-1", "encoded-surrogate"],
)
def test_a_body_that_is_not_valid_utf8_is_refused_like_invalid_json(raw: bytes) -> None:
    with pytest.raises(BodyNotObjectError):
        parse_json_object(raw)


def test_a_utf8_byte_order_mark_at_the_start_is_skipped_as_before() -> None:
    assert parse_json_object(b"\xef\xbb\xbf" + VALID_JSON.encode())["rating"] == 3
    with pytest.raises(BodyNotObjectError):
        parse_json_object(b"\xef\xbb\xbf")


@pytest.mark.parametrize(
    "number", ["5" * 5000, "-" + "1" * 5000, "1" * 101, "9" * 100, "1" * 5000 + ".5", "1e5000"]
)
def test_a_very_long_rating_number_gets_the_rating_message(number: str) -> None:
    body = VALID_JSON.replace('"rating":3', f'"rating":{number}').encode()
    data = parse_json_object(body)
    assert validate(data) == (None, [FieldIssue("rating", "Choose a rating from 1 to 5.")])


def test_a_very_long_number_in_a_text_field_gets_that_fields_message() -> None:
    body = VALID_JSON.replace('"P"', "7" * 5000).encode()
    assert validate(parse_json_object(body))[1] == [FieldIssue("product", "Product is required.")]


def test_out_of_range_number_never_shows_its_digits() -> None:
    marker = OutOfRangeNumber("8" * 5000)
    assert "8888" not in repr(marker)
    assert check_rating(marker) == (None, "Choose a rating from 1 to 5.")
