"""Part 27: the fitted context is reused inside one turn, and only there."""

from context_budget import TurnCache

PARTS = {"persona": "[Persona]\nभाऊसारखा बोल.", "facts": "फी चेनवर ठरते"}


def test_the_same_turn_fits_once():
    cache = TurnCache()

    first = cache.fit(PARTS, budget=400)
    second = cache.fit(PARTS, budget=400)

    assert first.text == second.text
    assert cache.misses == 1
    assert cache.hits == 1


def test_a_new_turn_gets_a_fresh_context():
    cache = TurnCache()
    cache.fit(PARTS, budget=400)

    cache.fit({**PARTS, "memory": "माझं गाव नाशिक आहे"}, budget=400)

    assert cache.misses == 2


def test_a_different_budget_is_not_reused():
    cache = TurnCache()
    cache.fit(PARTS, budget=400)

    cache.fit(PARTS, budget=200)

    assert cache.misses == 2
