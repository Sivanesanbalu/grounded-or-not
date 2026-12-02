"""Tests for claim verification logic and built-in examples."""

from grounded_or_not.examples import EXAMPLES
from grounded_or_not.verifier import Verdict, verify_answer


def test_supported_example() -> None:
    ex = EXAMPLES["supported"]
    report = verify_answer(ex.reference, ex.answer)

    assert report.overall_status == "GROUNDED"
    assert report.total_claims == 3
    assert report.supported_count == 3
    assert report.not_supported_count == 0
    assert report.uncertain_count == 0
    assert all(r.verdict is Verdict.SUPPORTED for r in report.results)
    assert all(r.explanation for r in report.results)


def test_unsupported_example() -> None:
    ex = EXAMPLES["unsupported"]
    report = verify_answer(ex.reference, ex.answer)

    assert report.overall_status == "UNGROUNDED"
    assert report.total_claims == 3
    assert report.not_supported_count == 3
    assert report.supported_count == 0
    assert all(r.verdict is Verdict.NOT_SUPPORTED for r in report.results)
    assert "Numeric mismatch" in report.results[0].explanation
    assert "Negation conflict" in report.results[1].explanation


def test_partially_supported_example() -> None:
    ex = EXAMPLES["partially_supported"]
    report = verify_answer(ex.reference, ex.answer)

    assert report.overall_status == "PARTIALLY_GROUNDED"
    assert report.total_claims == 3
    assert report.results[0].verdict is Verdict.SUPPORTED
    assert report.results[1].verdict is Verdict.UNCERTAIN
    assert report.results[2].verdict is Verdict.NOT_SUPPORTED


def test_empty_reference_returns_uncertain() -> None:
    report = verify_answer("", "Python was created in 1991.")
    assert report.total_claims == 1
    assert report.results[0].verdict is Verdict.UNCERTAIN
    assert "empty" in report.results[0].explanation.lower()


def test_empty_answer_returns_no_claims() -> None:
    report = verify_answer("Some reference text.", "   ")
    assert report.total_claims == 0
    assert report.overall_status == "NO_CLAIMS"


def test_missing_number_on_matching_topic_is_uncertain() -> None:
    ref = "The satellite orbits Earth every day."
    ans = "The satellite orbits Earth every 90 minutes."
    report = verify_answer(ref, ans)
    assert report.results[0].verdict is Verdict.UNCERTAIN
    assert "90" in report.results[0].explanation
