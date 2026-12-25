"""Bounded conversation window preserving latest complete user/assistant turns."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Turn:
 role:str
 content:str
_ALLOWED=frozenset({"user","assistant"})
def select(turns:list[Turn],max_turns:int=6,max_chars:int=12000)->list[Turn]:
 if max_turns<0 or max_chars<0: raise ValueError("limits cannot be negative")
 valid=[Turn(t.role,t.content.strip()) for t in turns if t.role in _ALLOWED and isinstance(t.content,str) and t.content.strip()]
 chosen=valid[-max_turns:] if max_turns else []
 kept=[]; used=0
 for t in reversed(chosen):
  if used+len(t.content)>max_chars: break
  kept.append(t); used+=len(t.content)
 return list(reversed(kept))
