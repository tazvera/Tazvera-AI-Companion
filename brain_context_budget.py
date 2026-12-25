"""Priority-based deterministic character budget for local model context."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Part:
 name:str
 text:str
 priority:int
@dataclass(frozen=True)
class Result:
 text:str
 used:int
 omitted:tuple[str,...]
def allocate(parts:list[Part],limit:int)->Result:
 if limit<0: raise ValueError("limit cannot be negative")
 ordered=sorted(enumerate(parts),key=lambda x:(-x[1].priority,x[0]))
 kept=[]; omitted=[]; remaining=limit
 for i,p in ordered:
  value=p.text or ""
  if not value: continue
  # one character is always kept back for the newline that joins the parts
  room=remaining-1
  if room<=0: omitted.append(p.name); continue
  piece=value[:room]
  kept.append(piece)
  if len(value)>room: omitted.append(p.name)
  remaining-=len(piece)+1
 text="\n".join(kept)
 return Result(text,len(text),tuple(omitted))
