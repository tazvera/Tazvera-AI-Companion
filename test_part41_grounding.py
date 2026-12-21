"""Part 41: a claim must be traceable to something that was given."""

from reasoning import ReasoningEngine

ENGINE = ReasoningEngine()


def issues(question: str, answer: str, facts: str = "") -> tuple[str, ...]:
    return ENGINE.self_check(question, answer, "mr", given_facts=facts).issues


def test_citing_documents_with_nothing_given_is_caught():
    found = issues("फी किती आहे हे सांगा", "दस्तऐवजानुसार फी बदलते असते का माहीत नाही.", facts="")

    assert any("cites a source" in issue for issue in found)


def test_citing_documents_when_facts_were_given_is_allowed():
    found = issues(
        "फी किती आहे हे सांगा",
        "दस्तऐवजानुसार फी चेनवर ठरते आणि ती बदलते.",
        facts="फी चेनवर ठरते",
    )

    assert not any("cites a source" in issue for issue in found)


def test_ignoring_the_facts_it_was_given_is_caught():
    found = issues(
        "फी किती आहे हे सांगा",
        "मला याबद्दल काहीच माहीत नाही असे वाटते बरं का हो.",
        facts="व्यवहाराची फी चेनवर ठरते",
    )

    assert any("does not use the facts" in issue for issue in found)
