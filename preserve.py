"""Names, numbers and sources are copied, never translated or invented.

A number that appears in an answer but nowhere in the material it was given is
either a memory slip or an invention. Either way it should be said out loud
rather than trusted.
"""

import re

NUMBER = re.compile(r"(?<![\w.])[+-]?\d[\d,]*(?:\.\d+)?")
# Words that look like a quantity in Marathi and Hindi, so "दोन" is not ignored.
WORD_NUMBERS = (
    "एक", "दोन", "तीन", "चार", "पाच", "सहा", "सात", "आठ", "नऊ", "दहा",
    "एक", "दो", "तीन", "चार", "पांच", "छह", "सात", "आठ", "नौ", "दस",
)


def numbers_in(text: str) -> set[str]:
    found = set()
    for raw in NUMBER.findall(text or ""):
        cleaned = raw.replace(",", "").rstrip(".")
        # A leading plus is the same number as without it; a minus is not.
        if cleaned.startswith("+"):
            cleaned = cleaned[1:]
        if cleaned:
            found.add(cleaned)
    return found


def invented_numbers(reply: str, given: str) -> list[str]:
    """Numbers in the reply that appear nowhere in what it was given."""
    allowed = numbers_in(given)
    return sorted(number for number in numbers_in(reply) if number not in allowed)


def instruction() -> str:
    return (
        "Copy every name, number and source exactly as given. Never translate a "
        "name, round a number, or invent one."
    )
