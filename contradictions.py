"""Two facts that cannot both be true.

This does not try to understand the facts. It looks for the honest, checkable
case: the same subject, and a different number. That is enough to say "these two
disagree — look at them", without guessing which one is right.
"""

import re

NUMBER = re.compile(r"\d[\d,]*\.?\d*")


def _numbers(text: str) -> set[str]:
    return {raw.replace(",", "").rstrip(".") for raw in NUMBER.findall(text or "")}


def _subject(entry) -> str:
    title = (getattr(entry, "title", "") or "").split(":", 1)
    return (title[1] if len(title) > 1 else title[0]).strip().casefold()


def find(entries) -> list[dict]:
    """Pairs of facts with the same subject and different numbers."""
    in_force = [entry for entry in entries if not getattr(entry, "superseded_by", "")]
    found: list[dict] = []

    for index, first in enumerate(in_force):
        for second in in_force[index + 1 :]:
            if _subject(first) != _subject(second) or not _subject(first):
                continue
            first_numbers = _numbers(getattr(first, "body", ""))
            second_numbers = _numbers(getattr(second, "body", ""))
            if first_numbers and second_numbers and first_numbers != second_numbers:
                found.append(
                    {
                        "subject": _subject(first),
                        "first": {"id": first.id, "numbers": sorted(first_numbers)},
                        "second": {"id": second.id, "numbers": sorted(second_numbers)},
                    }
                )
    return found
