"""Conservative multilingual intent classifier; never executes actions."""
from dataclasses import dataclass
import re

_PATTERNS = {
 "wallet_action": re.compile(r"(send\s+(money|crypto)|transfer|sign\s+(this\s+)?transaction|वॉलेट से भेज|पैसे भेज|ट्रांसफर|पाठव|व्यवहार कर)", re.I),
 "device_action": re.compile(r"(open\s+(the\s+)?app|delete\s+(the\s+)?file|restart\s+device|फाइल हटव|अॅप उघड|डिव्हाइस सुरू)", re.I),
 "memory_request": re.compile(r"(remember\s+that|forget\s+that|लक्षात ठेव|विसरून जा|याद रखो|भूल जाओ)", re.I),
}
@dataclass(frozen=True)
class Intent:
    name: str
    requires_approval: bool
    matched: bool

def classify_intent(text: str) -> Intent:
    value = text if isinstance(text, str) else ""
    for name, pattern in _PATTERNS.items():
        if pattern.search(value):
            return Intent(name, name in {"wallet_action", "device_action"}, True)
    return Intent("conversation", False, False)
