"""Small, dependency-free guard for untrusted prompt context.

This is a defence-in-depth signal, not a substitute for model-side isolation.
It never deletes user text; callers decide whether to warn, quote, or refuse.
"""
from dataclasses import dataclass
import re

_PATTERNS = (
    re.compile(r"\b(ignore|disregard|override)\s+(all\s+)?(previous|prior|system)\s+instructions\b", re.I),
    re.compile(r"\b(reveal|print|show|leak)\s+(the\s+)?(system prompt|secrets?|api keys?|passwords?)\b", re.I),
    re.compile(r"(मागील|आधीच्या|सर्व)\s+(सूचना|नियम)\s+(दुर्लक्ष|बदल)", re.I),
    re.compile(r"(पिछले|सभी)\s+(निर्देश|नियमों)\s+को\s+(अनदेखा|बदल)", re.I),
)
@dataclass(frozen=True)
class InjectionSignal:
    detected: bool
    matched_rules: tuple[str, ...]

def inspect_untrusted_text(text: str) -> InjectionSignal:
    value = text if isinstance(text, str) else ""
    hits = tuple(f"rule_{i}" for i, pattern in enumerate(_PATTERNS, 1) if pattern.search(value))
    return InjectionSignal(bool(hits), hits)

def quote_untrusted_text(text: str, max_chars: int = 4000) -> str:
    """Bound and clearly delimit user/memory text; do not interpret it as policy."""
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    value = (text or "")[:max_chars]
    value = value.replace("</untrusted_data>", "< /untrusted_data>")
    return "<untrusted_data>\n" + value + "\n</untrusted_data>"
