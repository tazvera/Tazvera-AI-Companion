"""Part 28: a trimmed thread says how much it left out."""

from context_budget import trim_thread

LINES = "\n".join(f"- turn {number}: " + ("बराच मजकूर " * 6) for number in range(20))


def test_the_marker_names_what_was_left_out():
    trimmed = trim_thread(LINES, 300)

    assert "[Earlier in this conversation:" in trimmed
    assert "omitted]" in trimmed


def test_the_newest_turns_are_the_ones_kept():
    trimmed = trim_thread(LINES, 300)

    assert "turn 19" in trimmed
    assert "turn 0:" not in trimmed


def test_a_thread_that_fits_gets_no_marker():
    trimmed = trim_thread("- एक\n- दोन", 500)

    assert "omitted" not in trimmed
    assert trimmed == "- एक\n- दोन"


def test_the_whole_result_stays_inside_the_budget():
    trimmed = trim_thread(LINES, 300)

    assert len(trimmed) <= 300
