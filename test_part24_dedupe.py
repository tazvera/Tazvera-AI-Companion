"""Part 24: the same line is not sent twice."""

from context_budget import dedupe_lines, fit_context


def test_the_same_line_with_different_punctuation_is_one_line():
    text = "- फी चेनवर ठरते\n- फी चेनवर ठरते.\n- फी, चेनवर ठरते"

    assert dedupe_lines(text).count("ठरते") == 1


def test_different_lines_are_all_kept():
    text = "- फी चेनवर ठरते\n- वॉलेट बॅकअप घ्या"

    assert len(dedupe_lines(text).splitlines()) == 2


def test_headers_and_blank_lines_are_not_collapsed():
    text = "[What the person told you]\n- माझं गाव नाशिक आहे\n\n[Shipped facts, each with its source]\n- फी चेनवर ठरते"

    assert "[What the person told you]" in dedupe_lines(text)
    assert "[Shipped facts, each with its source]" in dedupe_lines(text)


def test_a_fact_repeated_across_two_parts_is_sent_once():
    result = fit_context(
        {
            "persona": "[Persona]\nभाऊसारखा बोल.",
            "facts": "फी चेनवर ठरते",
            "memory": "फी चेनवर ठरते.",
        },
        budget=400,
    )

    assert result.text.count("ठरते") == 1
