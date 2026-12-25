"""Validate untrusted model output before the chat layer displays it."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Check:
 accepted:bool
 reason:str
 text:str
def validate(value:object,max_chars:int=12000)->Check:
 if max_chars<1: raise ValueError("max_chars must be positive")
 if not isinstance(value,str): return Check(False,"non_text_response","")
 text=value.strip()
 if not text: return Check(False,"empty_response","")
 if "\\x00" in text: return Check(False,"nul_character","")
 if len(text)>max_chars: return Check(False,"response_too_long",text[:max_chars])
 return Check(True,"ok",text)
