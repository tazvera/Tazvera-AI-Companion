"""Plain blockchain questions get checked answers; everything else is left alone."""

import pytest

from crypto_basics import TOPICS, answer


@pytest.mark.parametrize(
    "question, start",
    [
        ("What is a blockchain?", "A blockchain"),
        ("How does a DEX work?", "A DEX"),
        ("What is a smart contract?", "A smart contract"),
        ("वॉलेट कैसे काम करता है?", "क्रिप्टो वॉलेट"),
        ("RWA क्या है?", "RWA"),
        ("सोलाना के बारे में बताओ", "Solana"),
    ],
)
def test_a_general_question_is_answered(question, start):
    assert answer(question)[0].startswith(start)


@pytest.mark.parametrize(
    "question",
    ["Tazvera wallet क्या है?", "bitcoin price क्या है?", "should I buy bitcoin?",
     "DEX म्हणजे काय?", "Bitcoin और Ethereum में क्या फ़र्क है?", "आज मौसम कैसा है?"],
)
def test_other_questions_are_left_alone(question):
    assert answer(question) is None


def test_every_topic_has_both_languages():
    assert all(len(row) == 3 and row[1] and row[2] for row in TOPICS.values())
