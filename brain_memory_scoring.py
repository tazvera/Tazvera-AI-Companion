"""Explainable memory score combining relevance, confidence and recency."""
from dataclasses import dataclass
from datetime import datetime,timezone
import math
@dataclass(frozen=True)
class Score:
 value:float
 relevance:float
 confidence:float
 recency:float
def score(*,relevance:float,confidence:float,created_at:str,now:datetime|None=None,half_life_days:float=180)->Score:
 if half_life_days<=0: raise ValueError("half_life_days must be positive")
 for name,v in (("relevance",relevance),("confidence",confidence)):
  if not math.isfinite(v) or not 0<=v<=1: raise ValueError(f"{name} must be between 0 and 1")
 try:
  created=datetime.fromisoformat(created_at.replace("Z","+00:00"))
  if created.tzinfo is None: created=created.replace(tzinfo=timezone.utc)
 except (AttributeError,TypeError,ValueError): raise ValueError("created_at must be ISO-8601") from None
 current=now or datetime.now(timezone.utc)
 if current.tzinfo is None: current=current.replace(tzinfo=timezone.utc)
 age=max(0,(current-created).total_seconds()/86400)
 recency=0.5**(age/half_life_days)
 return Score(relevance*confidence*(0.5+0.5*recency),relevance,confidence,recency)
