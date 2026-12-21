"""Part 2: the three language instructions never mix."""

from local_provider import LANGUAGE_INSTRUCTIONS, build_prompt

MARATHI_ONLY = "आहे"
HINDI_ONLY = "है"


def test_each_language_has_its_own_line():
    assert set(LANGUAGE_INSTRUCTIONS) == {"mr", "hi", "en"}
    assert len(set(LANGUAGE_INSTRUCTIONS.values())) == 3


def test_the_marathi_line_carries_no_hindi():
    assert MARATHI_ONLY in LANGUAGE_INSTRUCTIONS["mr"]
    assert HINDI_ONLY not in LANGUAGE_INSTRUCTIONS["mr"]


def test_the_hindi_line_carries_no_marathi():
    assert HINDI_ONLY in LANGUAGE_INSTRUCTIONS["hi"]
    assert MARATHI_ONLY not in LANGUAGE_INSTRUCTIONS["hi"]


def test_the_english_line_carries_no_devanagari():
    assert not any("\u0900" <= character <= "\u097f" for character in LANGUAGE_INSTRUCTIONS["en"])


def test_a_prompt_contains_only_its_own_language_line():
    for language, instruction in LANGUAGE_INSTRUCTIONS.items():
        prompt = build_prompt("नमस्कार", language)

        assert instruction in prompt
        for other, other_instruction in LANGUAGE_INSTRUCTIONS.items():
            if other != language:
                assert other_instruction not in prompt, (language, other)


def test_an_unknown_language_falls_back_to_english():
    assert LANGUAGE_INSTRUCTIONS["en"] in build_prompt("hello", "de")
