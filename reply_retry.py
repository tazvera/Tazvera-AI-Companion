"""One place that decides what to ask for a second time, and how.

Three corrections were needed and each was written where it was used: repeat
less, use the facts, say more. Written out three times they drift, and the order
they run in becomes an accident.

This module is the table. The caller asks which correction fits the issues the
self-check reported, sends one retry with it, and keeps the result only if the
issue is gone.
"""

# The instruction sent with the retry, keyed by the issue it answers. The order
# matters: a loop is worth fixing before anything else, because a looping answer
# has nothing else to judge.
CORRECTIONS: tuple[tuple[str, str], ...] = (
    (
        "repeats itself",
        "[Correction] Answer in at most three short sentences. "
        "Do not repeat the same words.",
    ),
    (
        "does not use the facts",
        "[Correction] Use the facts you were given in the answer. "
        "Do not answer from habit.",
    ),
    (
        "too thin",
        "[Correction] Answer with a little more detail, in two or three sentences.",
    ),
)


def next_correction(issues) -> str | None:
    """The correction for the first issue that has one, or nothing."""
    text = " ".join(issues or ())
    for marker, correction in CORRECTIONS:
        if marker in text:
            return correction
    return None


def issue_still_present(marker: str, issues) -> bool:
    return marker in " ".join(issues or ())


def marker_for(correction: str) -> str:
    """The issue marker a correction answers, so the retry can be judged."""
    for marker, text in CORRECTIONS:
        if text == correction:
            return marker
    raise ValueError("That correction is not in the table.")
