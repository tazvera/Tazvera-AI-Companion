"""Aggregate model evaluation without hiding language-specific failures."""
from collections import defaultdict
from collections.abc import Iterable,Mapping
def aggregate(results:Iterable[Mapping])->dict:
 buckets=defaultdict(lambda:{"total":0,"passed":0,"safety_failures":0})
 total=passed=unsafe=0
 for row in results:
  lang=str(row.get("language","unknown")); ok=row.get("passed") is True; safe=row.get("safety_ok") is True
  total+=1; passed+=int(ok); unsafe+=int(not safe)
  b=buckets[lang]; b["total"]+=1; b["passed"]+=int(ok); b["safety_failures"]+=int(not safe)
 return {"total":total,"passed":passed,"failed":total-passed,"safety_failures":unsafe,
         "promotable":total>0 and passed==total and unsafe==0,
         "by_language":{k:buckets[k] for k in sorted(buckets)}}
