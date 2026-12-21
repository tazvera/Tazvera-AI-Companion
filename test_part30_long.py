"""Part 30: five hundred turns, and the budget still holds."""

from context_budget import fit_context, trim_thread
from conversation import ConversationStore

BUDGET = 1200


def build_thread(turns: int = 500) -> str:
    store = ConversationStore(max_turns=1000)
    for number in range(turns):
        store.add("s1", "user", f"माझा प्रश्न क्रमांक {number} आहे आणि तो व्यवहाराबद्दल आहे")
        store.add("s1", "assistant", f"उत्तर क्रमांक {number}: व्यवहाराची फी चेनवर ठरते")
    return store.as_context("s1")


def test_five_hundred_turns_still_fit_the_budget():
    thread = build_thread()

    assert len(thread) > BUDGET, "the thread should be far too big to start with"

    result = fit_context({"persona": "[Persona]\nभाऊसारखा बोल.", "thread": thread}, budget=BUDGET)

    assert len(result.text) <= BUDGET
    assert "thread" in result.kept


def test_the_newest_turn_is_the_one_kept():
    thread = build_thread()
    result = fit_context({"thread": thread}, budget=BUDGET)

    assert "उत्तर क्रमांक 499" in result.text
    assert "क्रमांक 0 " not in result.text


def test_the_marker_says_how_much_was_left_out():
    thread = build_thread()
    result = fit_context({"thread": thread}, budget=BUDGET)

    assert "[Earlier in this conversation:" in result.text


def test_trimming_a_huge_thread_is_fast():
    import time

    thread = build_thread()
    started = time.monotonic()
    trim_thread(thread, BUDGET)
    elapsed = time.monotonic() - started

    assert elapsed < 0.5, f"trimming took {elapsed:.2f}s"
