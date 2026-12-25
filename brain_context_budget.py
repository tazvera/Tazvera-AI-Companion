"""Deterministic character-budget allocator for local model context."""
from dataclasses import dataclass

@dataclass(frozen=True)
class ContextPart:
    name: str
    text: str
    priority: int

@dataclass(frozen=True)
class ContextBudgetResult:
    text: str
    used_chars: int
    omitted: tuple[str, ...]

def allocate_context(parts: list[ContextPart], max_chars: int) -> ContextBudgetResult:
    if max_chars < 0:
        raise ValueError("max_chars cannot be negative")
    # Highest priority first; original order breaks ties deterministically.
    ordered = sorted(enumerate(parts), key=lambda pair: (-pair[1].priority, pair[0]))
    kept: dict[int, str] = {}
    remaining = max_chars
    omitted: list[str] = []
    for index, part in ordered:
        text = part.text or ""
        if not text:
            continue
        if remaining <= 0:
            omitted.append(part.name)
            continue
        if len(text) <= remaining:
            kept[index] = text
            remaining -= len(text)
        else:
            # Do not split a Unicode code point; Python slicing is code-point safe.
            kept[index] = text[:remaining]
            remaining = 0
            omitted.append(part.name)
    assembled = "\n".join(kept[i] for i in sorted(kept))
    return ContextBudgetResult(assembled, len(assembled), tuple(omitted))
