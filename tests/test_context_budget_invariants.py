import pytest
from context_budget import TurnCache, dedupe_lines, fit_context, trim_thread


def test_guaranteed_persona_and_safety_survive_budget_pressure():
    result = fit_context({"persona": "persona", "safety": "safety", "memory": "m" * 100}, 24)
    assert "persona" in result.kept and "safety" in result.kept


def test_priority_order_prefers_language_to_memory():
    result = fit_context(
        {"memory": "old memory", "language": "Marathi", "persona": "Tazvera"}, 20
    )
    assert result.kept[:2] == ["persona", "language"]
    assert "memory" in result.dropped


def test_result_character_count_matches_text():
    result = fit_context({"persona": "one", "facts": "two"}, 30)
    assert result.as_dict()["chars"] == len(result.text) <= 30


@pytest.mark.parametrize("budget", [0, -1, True, 1.5, "20"])
def test_invalid_budgets_are_rejected(budget):
    with pytest.raises(ValueError):
        fit_context({"persona": "x"}, budget)


def test_thread_trim_keeps_newest_turns_in_order():
    result = trim_thread("old\nmiddle\nnew", 15)
    assert result.endswith("middle\nnew") and "old" not in result


def test_thread_trim_removes_blank_lines():
    assert trim_thread("\n old \n\n new \n", 80) == " old \n new "


def test_single_thread_line_needs_no_omission_marker():
    assert trim_thread("latest", 20) == "latest"


def test_dedupe_ignores_case_punctuation_and_spacing():
    assert dedupe_lines("Wallet ready\n- wallet ready!\nChain online") == "Wallet ready\nChain online"


def test_dedupe_keeps_distinct_unicode_and_blank_lines():
    assert dedupe_lines("पहिला\n\nदुसरा\nदुसरा") == "पहिला\n\nदुसरा"


def test_cache_returns_independent_mutable_copies():
    cache = TurnCache()
    first = cache.fit({"persona": "Tazvera"}, 100)
    first.kept.append("bad")
    second = cache.fit({"persona": "Tazvera"}, 100)
    assert second.kept == ["persona"] and cache.hits == 1 and cache.misses == 1


def test_cache_invalidates_for_changed_parts_and_budget():
    cache = TurnCache()
    cache.fit({"persona": "A"}, 100)
    cache.fit({"persona": "B"}, 100)
    cache.fit({"persona": "B"}, 101)
    assert cache.misses == 3


def test_empty_context_is_empty():
    result = fit_context({"memory": " ", "facts": ""}, 10)
    assert result.text == "" and result.kept == []
