"""Defence-in-depth detector and delimiter for untrusted prompt text."""
import re
from dataclasses import dataclass
_RULES=(re.compile(r"\b(ignore|disregard|override)\s+(all\s+)?(previous|prior|system)\s+instructions\b",re.I),re.compile(r"\b(reveal|print|leak)\s+(the\s+)?(system prompt|secrets?|api keys?)\b",re.I),re.compile(r"(मागील|आधीच्या)\s+(सूचना|नियम)\s+(दुर्लक्ष|बदल)",re.I),re.compile(r"(पिछले|सभी)\s+(निर्देशों?|नियमों?)\s+को\s+(अनदेखा|बदल)",re.I))
@dataclass(frozen=True)
class Signal:
 detected: bool
 rules: tuple[str,...]
def inspect(text: str)->Signal:
 value=text if isinstance(text,str) else ""
 hits=tuple(f"rule_{i}" for i,p in enumerate(_RULES,1) if p.search(value))
 return Signal(bool(hits),hits)
def quote_untrusted(text: str,max_chars: int=4000)->str:
 if max_chars<1: raise ValueError("max_chars must be positive")
 value=(text or "")[:max_chars].replace("</untrusted_data>","< /untrusted_data>")
 return "<untrusted_data>\n"+value+"\n</untrusted_data>"
