"""Stable duplicate detection for user-approved memory strings."""
import hashlib,re,unicodedata
def normalise(text:str)->str:
 value=unicodedata.normalize("NFKC",text or "").casefold()
 value=re.sub(r"\s+"," ",value).strip()
 return re.sub(r"^[\W_]+|[\W_]+$","",value,flags=re.UNICODE)
def fingerprint(text:str)->str:
 return hashlib.sha256(normalise(text).encode("utf-8")).hexdigest()
def deduplicate(items:list[str])->list[str]:
 seen=set(); out=[]
 for item in items:
  key=fingerprint(item)
  if normalise(item) and key not in seen: seen.add(key); out.append(item)
 return out
