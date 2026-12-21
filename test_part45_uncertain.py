"""Part 45: certainty without a fact is called out."""

from reasoning import ReasoningEngine

ENGINE = ReasoningEngine()


def issues(answer: str, facts: str = "") -> tuple[str, ...]:
    return ENGINE.self_check("फी किती आहे हे सांगा", answer, "mr", given_facts=facts).issues


def test_certainty_with_no_fact_is_flagged():
    found = issues("फी नक्कीच 10 आहे असे म्हणता येईल.")

    assert any("certainty" in issue.lower() for issue in found)


def test_saying_it_is_uncertain_passes():
    found = issues("मला खात्री नाही; कदाचित फी बदलत असेल, पण माझ्याकडे नोंद नाही.")

    assert not any("certainty" in issue.lower() for issue in found)


def test_certainty_with_a_fact_behind_it_is_allowed():
    found = issues("फी चेनवर ठरते, हे नक्कीच नोंदीत आहे.", facts="फी चेनवर ठरते")

    assert not any("certainty" in issue.lower() for issue in found)


def test_english_certainty_is_caught_too():
    found = issues("It is definitely 10, guaranteed.")

    assert any("certainty" in issue.lower() for issue in found)
