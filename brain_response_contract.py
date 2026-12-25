"""Validate model output before it is exposed to the chat layer."""
from dataclasses import dataclass

@dataclass(frozen=True)
class ResponseCheck:
    accepted: bool
    reason: str
    text: str

def validate_response(value: object, *, max_chars: int = 12000) -> ResponseCheck:
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    if not isinstance(value, str):
        return ResponseCheck(False, "non_text_response", "")
    text = value.strip()
    if not text:
        return ResponseCheck(False, "empty_response", "")
    if len(text) > max_chars:
        return ResponseCheck(False, "response_too_long", text[:max_chars])
    if "\x00" in text:
        return ResponseCheck(False, "nul_character", "")
    return ResponseCheck(True, "ok", text)
