"""Which checks fire, counted — never what the person said.

A check that fires on every answer is either a strict model or a wrong rule, and
there is no way to tell without counting. Only the kind of issue is kept; no
message, no answer, no name.
"""

from collections import Counter

_COUNTS: Counter[str] = Counter()


def kind(issue: str) -> str:
    """The kind of issue, without its content."""
    text = (issue or "").strip().lower()
    if text.startswith("answer is empty"):
        return "empty"
    if "repeats itself" in text:
        return "repetition"
    if "too thin" in text:
        return "thin"
    if "action" in text:
        return "action_claim"
    if "does not share content tokens" in text:
        return "off_topic"
    if "does not use the facts" in text:
        return "facts_ignored"
    if "cites a source" in text:
        return "source_without_facts"
    if "claims to sense a feeling" in text:
        return "mind_reading"
    if "claims certainty" in text:
        return "certainty_without_fact"
    if "number not in the given facts" in text:
        return "number_invented"
    return "other"


def record(issues) -> None:
    for issue in issues or ():
        _COUNTS[kind(issue)] += 1


def counts() -> dict[str, int]:
    return dict(_COUNTS)


def reset() -> None:
    _COUNTS.clear()
