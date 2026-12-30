"""TurnCache must preserve the full fitted result and isolate cache keys."""

from context_budget import BudgetedContext, TurnCache


def test_cache_hit_preserves_kept_and_dropped_metadata():
    cache = TurnCache()
    parts = {
        "persona": "Tazvera persona",
        "facts": "A concise fact",
        "memory": "A long memory that will not fit",
    }
    first = cache.fit(parts, budget=30)
    second = cache.fit(parts, budget=30)

    assert second.text == first.text
    assert second.kept == first.kept
    assert second.dropped == first.dropped
    assert cache.hits == 1
    assert cache.misses == 1


def test_cache_hit_returns_fresh_metadata_lists():
    cache = TurnCache()
    parts = {"persona": "Persona", "facts": "Fact", "memory": "Memory"}
    first = cache.fit(parts, budget=100)
    first.kept.append("caller-corruption")
    first.dropped.append("caller-corruption")

    second = cache.fit(parts, budget=100)

    assert "caller-corruption" not in second.kept
    assert "caller-corruption" not in second.dropped
    assert second.kept == ["persona", "facts", "memory"]


def test_mutating_a_cache_hit_does_not_change_later_hits():
    cache = TurnCache()
    parts = {"persona": "Persona", "memory": "Memory"}
    cache.fit(parts, budget=100)
    second = cache.fit(parts, budget=100)
    second.kept.clear()
    second.dropped.append("fake")

    third = cache.fit(parts, budget=100)

    assert third.kept == ["persona", "memory"]
    assert third.dropped == []


def test_cache_key_does_not_collide_when_values_contain_delimiters():
    cache = TurnCache()
    first_parts = {"alpha": "one|beta:two"}
    second_parts = {"alpha": "one", "beta": "two"}

    first = cache.fit(first_parts, budget=100)
    second = cache.fit(second_parts, budget=100)

    assert first.text != second.text
    assert cache.misses == 2
    assert cache.hits == 0


def test_cache_key_distinguishes_budget_values():
    cache = TurnCache()
    parts = {"persona": "Persona", "memory": "A memory that may not fit"}
    wide = cache.fit(parts, budget=100)
    narrow = cache.fit(parts, budget=10)

    assert wide.text != narrow.text
    assert cache.misses == 2


def test_cache_key_is_independent_of_mapping_insertion_order():
    cache = TurnCache()
    first = cache.fit({"persona": "Persona", "facts": "Fact"}, budget=100)
    second = cache.fit({"facts": "Fact", "persona": "Persona"}, budget=100)

    assert second.text == first.text
    assert cache.hits == 1
    assert cache.misses == 1


def test_cache_recomputes_when_any_part_changes():
    cache = TurnCache()
    cache.fit({"persona": "Persona", "facts": "Old fact"}, budget=100)
    changed = cache.fit({"persona": "Persona", "facts": "New fact"}, budget=100)

    assert "New fact" in changed.text
    assert "Old fact" not in changed.text
    assert cache.misses == 2


def test_cache_recomputes_when_budget_changes_even_if_parts_do_not():
    cache = TurnCache()
    cache.fit({"persona": "Persona", "facts": "Fact"}, budget=100)
    cache.fit({"persona": "Persona", "facts": "Fact"}, budget=99)

    assert cache.misses == 2
    assert cache.hits == 0


def test_cached_empty_context_keeps_empty_metadata():
    cache = TurnCache()
    first = cache.fit({"memory": ""}, budget=100)
    second = cache.fit({"memory": ""}, budget=100)

    assert isinstance(first, BudgetedContext)
    assert second == BudgetedContext()
    assert cache.hits == 1


def test_cache_hit_does_not_retain_the_original_parts_mapping():
    cache = TurnCache()
    parts = {"persona": "Persona", "facts": "Original"}
    cache.fit(parts, budget=100)
    parts["facts"] = "Mutated"

    cached = cache.fit({"persona": "Persona", "facts": "Original"}, budget=100)

    assert "Original" in cached.text
    assert "Mutated" not in cached.text


def test_cache_key_handles_unicode_and_empty_strings():
    cache = TurnCache()
    first = cache.fit({"persona": "नमस्कार", "facts": ""}, budget=100)
    second = cache.fit({"persona": "नमस्कार", "facts": ""}, budget=100)

    assert second.text == first.text
    assert cache.hits == 1
