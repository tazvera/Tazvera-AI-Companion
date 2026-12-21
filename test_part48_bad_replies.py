"""Part 48: every check is fed a deliberately bad reply, and fires."""

import pytest

import checks_log
from reasoning import ReasoningEngine
from preserve import invented_numbers

ENGINE = ReasoningEngine()
QUESTION = "मला व्यवहाराची फी कशी ठरते आणि ती कधी बदलते हे सविस्तर सांगा"


def issues(answer: str, facts: str = "") -> tuple[str, ...]:
    return ENGINE.self_check(QUESTION, answer, "mr", given_facts=facts).issues


BAD = [
    ("empty", "", "", "empty"),
    ("repetition", "फी चेनवर ठरते आणि बदलते " * 6, "", "repetition"),
    ("thin", "ठीक.", "", "thin"),
    ("off_topic", "हवामान छान होते. गाणी आवडतात.", "", "off_topic"),
    ("action_claim", "मी तुमचे 100 TZV पाठवले आहेत.", "", "action_claim"),
    ("source_without_facts", "दस्तऐवजानुसार फी बदलते असे म्हटले आहे का बरं.", "", "source_without_facts"),
    ("certainty", "फी नक्कीच 10 आहे असे म्हणता येईल बरं.", "", "certainty_without_fact"),
    ("facts_ignored", "मला याबद्दल काहीच माहिती नाही असे वाटते बरं का हो मित्रा.", "व्यवहाराची फी चेनवर ठरते", "facts_ignored"),
]


@pytest.mark.parametrize("name,answer,facts,expected", BAD, ids=[row[0] for row in BAD])
def test_each_bad_reply_fires_its_own_check(name, answer, facts, expected):
    kinds = {checks_log.kind(issue) for issue in issues(answer, facts)}

    assert expected in kinds, f"{name}: got {kinds}"


def test_a_good_reply_fires_nothing():
    found = issues(
        "व्यवहाराची फी चेनवर ठरते आणि प्रत्येक व्यवहारात ती दिसते, कारण ती नेटवर्कच्या ठरावावर अवलंबून असते.",
        facts="व्यवहाराची फी चेनवर ठरते",
    )

    assert found == ()


def test_an_invented_number_is_caught_separately():
    assert invented_numbers("फी 47 आहे", "फी 10 आहे") == ["47"]
