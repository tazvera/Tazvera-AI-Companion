"""Part 22: the persona is never the thing that gets dropped."""

from context_budget import GUARANTEED, fit_context


def test_the_persona_is_marked_as_guaranteed():
    assert "persona" in GUARANTEED


def test_a_tiny_budget_still_keeps_the_persona():
    result = fit_context(
        {
            "persona": "[Persona]\nभाऊसारखा बोल.",
            "language": "Required response language: Marathi",
            "facts": "फी चेनवर ठरते",
            "memory": "माझं गाव नाशिक आहे",
        },
        budget=30,
    )

    assert "persona" in result.kept
    assert "[Persona]" in result.text
    assert "facts" in result.dropped


def test_the_persona_survives_even_alone_in_a_huge_context():
    big = "x" * 5000
    result = fit_context(
        {"persona": "[Persona]\nशांत राहा.", "facts": big, "memory": big},
        budget=60,
    )

    assert "[Persona]" in result.text
    assert "facts" not in result.kept
