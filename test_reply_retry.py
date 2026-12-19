"""The corrections live in one table, in a deliberate order."""

import pytest

from reply_retry import CORRECTIONS, issue_still_present, marker_for, next_correction


def test_a_loop_is_fixed_before_anything_else():
    issues = [
        "Answer does not use the facts it was given.",
        "Answer repeats itself instead of finishing.",
    ]

    correction = next_correction(issues)

    assert "Do not repeat the same words" in correction


def test_an_ignored_fact_gets_its_own_correction():
    correction = next_correction(["Answer does not use the facts it was given."])

    assert "Use the facts you were given" in correction


def test_a_thin_answer_gets_a_request_for_detail():
    correction = next_correction(["Answer is too thin for a detailed question."])

    assert "a little more detail" in correction


def test_nothing_to_fix_means_no_retry():
    assert next_correction([]) is None
    assert next_correction(["Answer is empty."]) is None


def test_every_correction_can_be_traced_back_to_its_issue():
    for marker, correction in CORRECTIONS:
        assert marker_for(correction) == marker


def test_an_unknown_correction_is_refused():
    with pytest.raises(ValueError):
        marker_for("something that is not in the table")


def test_the_marker_check_reads_the_issues():
    assert issue_still_present("repeats itself", ["Answer repeats itself instead of finishing."])
    assert not issue_still_present("repeats itself", ["Answer is too thin for a detailed question."])
