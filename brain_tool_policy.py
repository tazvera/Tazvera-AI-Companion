"""Deny-by-default policy for proposed tools; this module never executes them."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Decision:
 allowed:bool
 requires_approval:bool
 reason:str
_READ_ONLY=frozenset({"get_time","get_weather","search_local_docs"})
_APPROVAL=frozenset({"open_url","send_message","device_command"})
_DENIED=frozenset({"sign_transaction","transfer_funds","export_private_key","shell"})
def decide(name:str,arguments:object)->Decision:
 if not isinstance(name,str) or not name.strip(): return Decision(False,False,"invalid_tool_name")
 if not isinstance(arguments,dict): return Decision(False,False,"arguments_must_be_object")
 if name in _DENIED: return Decision(False,False,"tool_explicitly_denied")
 if name in _READ_ONLY: return Decision(True,False,"read_only_allowlist")
 if name in _APPROVAL: return Decision(True,True,"explicit_user_approval_required")
 return Decision(False,False,"unknown_tool_denied")
