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
    "reasoning": 92,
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


def trim_thread(text: str, budget: int) -> str:
    """Keep the newest turns of a conversation that fit.

    The thread used to be all-or-nothing: if the whole thing did not fit, every
    turn was dropped and the model forgot what was said one message ago. The
    recent turns matter more than the old ones, so the old ones go first.
    """
    lines = [line for line in (text or "").splitlines() if line.strip()]
    if not lines:
        return ""

    kept: list[str] = []
    used = 0
    for line in reversed(lines):
        if used + len(line) + 1 > budget:
            break
        kept.append(line)
        used += len(line) + 1

    return "\n".join(reversed(kept))


def _fingerprint(line: str) -> str:
    """A line's meaning without its punctuation, spacing or case."""
    stripped = (line or "").strip().lstrip("-").strip()
    return "".join(character for character in stripped.casefold() if character.isalnum())


def dedupe_lines(text: str) -> str:
    """Keep the first line of each meaning; drop the repeats.

    The same fact often arrives twice — once from memory, once from the facts —
    and a small model reads the second copy as emphasis.
    """
    seen: set[str] = set()
    kept: list[str] = []
    for line in (text or "").splitlines():
        fingerprint = _fingerprint(line)
        if fingerprint and fingerprint in seen:
            continue
        if fingerprint:
            seen.add(fingerprint)
        kept.append(line)
    return "\n".join(kept)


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

        remaining = budget - len(result.text)
        if name == "thread" and len(text) > remaining > 0:
            # Keep the newest turns rather than losing the whole exchange.
            text = trim_thread(text, remaining - 1)

        candidate = f"{result.text}\n{text}" if result.text else text
        if len(candidate) > budget and name not in GUARANTEED:
            result.dropped.append(name)
            continue

        result.text = candidate
        result.kept.append(name)

    # Two parts can say the same thing in two ways; the model should read it once.
    result.text = dedupe_lines(result.text)
    return result
