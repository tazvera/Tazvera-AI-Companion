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
 kept={}; omitted=[]; remaining=limit
 for i,p in ordered:
  value=p.text or ""
  if not value: continue
  if remaining<=0: omitted.append(p.name); continue
  kept[i]=value[:remaining]
  if len(value)>remaining: omitted.append(p.name)
  remaining-=len(kept[i])
 return Result("\n".join(kept[i] for i in sorted(kept)),sum(map(len,kept.values()))+max(0,len(kept)-1),tuple(omitted))
