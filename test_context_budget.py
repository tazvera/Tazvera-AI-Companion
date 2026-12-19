"""A small model only reads what fits, so the context has to be ranked."""

from context_budget import fit_context


def parts(**overrides) -> dict:
    base = {
        "persona": "[Persona] You are Tazvera.",
        "thread": "[Earlier] user: नमस्कार",
        "facts": "[Facts] पुणे महाराष्ट्रात आहे.",
        "events": "[Events] आज पाऊस पडला होता.",
        "memory": "[Memory] मला मराठी आवडते.",
    }
    base.update(overrides)
    return base


def test_everything_fits_when_the_budget_is_roomy():
    result = fit_context(parts(), budget=5000)

    assert result.dropped == []
    assert set(result.kept) == {"persona", "thread", "facts", "events", "memory"}
    assert "Tazvera" in result.text


def test_the_persona_is_never_dropped_first():
    result = fit_context(parts(), budget=60)

    assert "persona" in result.kept
    assert "memory" in result.dropped, "the weakest part goes first"


def test_a_part_is_dropped_whole_not_cut_in_half():
    long_facts = "[Facts] " + "पुणे महाराष्ट्रात आहे. " * 20
    result = fit_context(parts(facts=long_facts), budget=120)

    assert "facts" in result.dropped
    assert long_facts not in result.text
    assert not result.text.endswith("पुणे महाराष्ट्रा"), "no half sentence"


def test_empty_parts_are_ignored():
    result = fit_context(parts(memory="   ", events=""), budget=5000)

    assert "memory" not in result.kept
    assert "events" not in result.kept


def test_the_budget_is_respected():
    result = fit_context(parts(), budget=90)

    assert len(result.text) <= 90


def test_the_report_says_what_happened():
    report = fit_context(parts(), budget=60).as_dict()

    assert "kept" in report and "dropped" in report and "chars" in report
