"""Keep the context small enough that a small model actually reads it.

A 0.5B or 1.5B model starts ignoring instructions once the prompt is long: it
answers the last thing it saw, or forgets the persona entirely. Everything this
project can add — persona, memories, events, facts — competes for the same
window.

So the parts are ranked, and the lowest-value part is dropped first when the
budget is tight. Nothing is silently cut mid-sentence: a part either fits whole
or is left out, and the caller is told which.
"""

import json
from dataclasses import dataclass, field

# Enough for the persona and a few short facts, small enough for a tiny model.
DEFAULT_BUDGET_CHARS = 2000

# Higher wins when space is short: what the user just told the machine beats an
# old memory, and the persona is never dropped.
PRIORITY = {
    "persona": 100,
    "language": 95,
    "safety": 98,
    "reasoning": 92,
    "thread": 90,
    "facts": 80,
    "events": 60,
    "memory": 40,
}


# A part that must survive whatever the budget says. Without the persona the
# companion stops being itself, so it is never the thing that gets dropped.
GUARANTEED = {"persona", "safety"}


@dataclass
class BudgetedContext:
    text: str = ""
    kept: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"kept": self.kept, "dropped": self.dropped, "chars": len(self.text)}


def _validate_budget(budget: int) -> None:
    if isinstance(budget, bool) or not isinstance(budget, int) or budget <= 0:
        raise ValueError("context budget must be a positive integer")


def trim_thread(text: str, budget: int) -> str:
    """Keep the newest turns of a conversation that fit.

    The thread used to be all-or-nothing: if the whole thing did not fit, every
    turn was dropped and the model forgot what was said one message ago. The
    recent turns matter more than the old ones, so the old ones go first.
    """
    _validate_budget(budget)
    lines = [line for line in (text or "").splitlines() if line.strip()]
    if not lines:
        return ""

    # Room is set aside for the line that says how much was left out, so the
    # marker cannot be squeezed away by a thread that fills the budget exactly.
    reserve = min(60, budget // 4) if len(lines) > 1 else 0
    limit = max(budget - reserve, 0)

    kept: list[str] = []
    used = 0
    for line in reversed(lines):
        if used + len(line) + 1 > limit:
            break
        kept.append(line)
        used += len(line) + 1

    kept_in_order = list(reversed(kept))
    omitted = len(lines) - len(kept_in_order)
    if omitted <= 0:
        return "\n".join(kept_in_order)

    # The model is told that something came before, and how much. Inventing a
    # summary of what it did not read would be worse than saying this much.
    marker = f"[Earlier in this conversation: {omitted} message(s) omitted]"
    if len(marker) + 1 + used > budget:
        return "\n".join(kept_in_order)

    return marker + "\n" + "\n".join(kept_in_order)


class TurnCache:
    """A context fitted once for one turn, and reused inside that turn only.

    A retry inside the same turn asks for the same context again. Rebuilding it
    costs time and can even give a slightly different answer; this keeps the one
    that was already sent. It is thrown away when the turn ends, so the next
    message never sees a stale context.
    """

    def __init__(self) -> None:
        self._entry: tuple[str, BudgetedContext] | None = None
        self.hits = 0
        self.misses = 0

    @staticmethod
    def _key(parts: dict[str, str], budget: int) -> str:
        return json.dumps([budget, sorted(parts.items())], ensure_ascii=False, separators=(",", ":"))

    def fit(self, parts: dict[str, str], budget: int) -> BudgetedContext:
        key = self._key(parts, budget)
        if self._entry is not None and self._entry[0] == key:
            self.hits += 1
            cached = self._entry[1]
            return BudgetedContext(
                text=cached.text,
                kept=list(cached.kept),
                dropped=list(cached.dropped),
            )
        self.misses += 1
        result = fit_context(parts, budget=budget)
        self._entry = (
            key,
            BudgetedContext(
                text=result.text,
                kept=list(result.kept),
                dropped=list(result.dropped),
            ),
        )
        return result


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
    _validate_budget(budget)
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
