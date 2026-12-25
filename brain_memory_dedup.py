"""Stable duplicate detection for user-approved memory strings."""
import hashlib
import re
import unicodedata

def normalise_memory(text: str) -> str:
    value = unicodedata.normalize("NFKC", text or "").casefold()
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(r"^[\W_]+|[\W_]+$", "", value, flags=re.UNICODE)
    return value

def memory_fingerprint(text: str) -> str:
    normalised = normalise_memory(text)
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()

def deduplicate_memories(items: list[str]) -> list[str]:
    """Keep first occurrence; return original text, not normalised content."""
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        key = memory_fingerprint(item)
        if key not in seen and normalise_memory(item):
            seen.add(key)
            result.append(item)
    return result
