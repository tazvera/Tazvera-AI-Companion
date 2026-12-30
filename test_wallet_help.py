"""Wallet how-to answers: only what the wallet's own guide says."""

import pytest

from wallet_help import answer


@pytest.mark.parametrize(
    "question, expected",
    [
        ("How do I send coins?", "Home > Send"),
        ("बैकअप कैसे लें?", "Backup and restore"),
        ("भाषा कैसे बदलें?", "Settings > Language"),
        ("नेटवर्क कहाँ बदलें?", "Settings"),
        ("Where is scan?", "top of the Home"),
        ("पैसे कैसे भेजें?", "Home > Send"),
    ],
)
def test_a_how_to_question_is_answered(question, expected):
    assert expected in answer(question)[0]


@pytest.mark.parametrize(
    "question",
    ["पैसे भेजो", "send money to Ramesh", "why did my send fail?",
     "पैसे भेजे पर नहीं पहुँचे, कैसे देखूँ?", "How do I swap tokens?", "आज मौसम कैसा है?"],
)
def test_anything_else_is_left_alone(question):
    assert answer(question) is None
