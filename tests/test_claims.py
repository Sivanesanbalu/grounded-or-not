"""Tests for deterministic claim splitting."""

from grounded_or_not.claims import split_claims


def test_split_basic_sentences() -> None:
    text = "Python is dynamically typed. It supports multiple paradigms! Does it have a GIL?"
    assert split_claims(text) == [
        "Python is dynamically typed.",
        "It supports multiple paradigms!",
        "Does it have a GIL?",
    ]


def test_split_preserves_decimals_and_abbreviations() -> None:
    text = "U.S. inflation reached 3.14% in Q1, e.g. energy rose. Dr. Smith agreed."
    assert split_claims(text) == [
        "U.S. inflation reached 3.14% in Q1, e.g. energy rose.",
        "Dr. Smith agreed.",
    ]


def test_split_bullets_and_semicolons() -> None:
    text = "- First point; second point.\n2. Third point.\n   \n"
    assert split_claims(text) == [
        "First point",
        "second point.",
        "Third point.",
    ]


def test_split_empty_or_whitespace() -> None:
    assert split_claims("") == []
    assert split_claims("   \n\t  ") == []
