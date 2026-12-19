"""Keep the context small enough that a small model actually reads it.

A 0.5B or 1.5B model starts ignoring instructions once the prompt is long: it
answers the last thing it saw, or forgets the persona entirely. Everything this
project can add — persona, memories, events, facts — competes for the same
window.

So the parts are ranked, and the lowest-value part is dropped first when the
budget is tight. Nothing is silently cut mid-sentence: a part either fits whole
or is left out, and the caller is told which.
"""

from dataclasses import dataclass, field

# Enough for the persona and a few short facts, small enough for a tiny model.
DEFAULT_BUDGET_CHARS = 2000

# Higher wins when space is short: what the user just told the machine beats an
# old memory, and the persona is never dropped.
PRIORITY = {
    "persona": 100,
    "language": 95,
    "thread": 90,
    "facts": 80,
    "events": 60,
    "memory": 40,
}


# A part that must survive whatever the budget says. Without the persona the
# companion stops being itself, so it is never the thing that gets dropped.
GUARANTEED = {"persona"}


@dataclass
class BudgetedContext:
    text: str = ""
    kept: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"kept": self.kept, "dropped": self.dropped, "chars": len(self.text)}


def fit_context(parts: dict[str, str], budget: int = DEFAULT_BUDGET_CHARS) -> BudgetedContext:
    """Assemble the parts that fit, highest priority first.

    A part that would overflow the budget is dropped whole rather than halved:
    a sentence cut in the middle teaches a small model the wrong thing.
    """
    result = BudgetedContext()

    ordered = sorted(
        ((name, (text or "").strip()) for name, text in parts.items()),
        key=lambda item: PRIORITY.get(item[0], 0),
        reverse=True,
    )

    for name, text in ordered:
        if not text:
            continue

        candidate = f"{result.text}\n{text}" if result.text else text
        if len(candidate) > budget and name not in GUARANTEED:
            result.dropped.append(name)
            continue

        result.text = candidate
        result.kept.append(name)

    return result
