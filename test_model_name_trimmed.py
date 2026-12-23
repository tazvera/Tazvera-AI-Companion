"""A model name or URL with a stray space still works."""

from model_pick import choose


def test_a_trailing_space_in_the_name_is_ignored():
    assert choose(configured="  qwen3.5:4b  ") == "qwen3.5:4b"


def test_an_empty_name_falls_through_to_ollama():
    # Nothing installed here, so the answer is the empty string, not a crash.
    assert choose(base_url="  http://127.0.0.1:1  ", configured="  ") == ""
